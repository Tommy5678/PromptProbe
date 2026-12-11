r"""net_helper.py - puts the addresses a sample tries to reach ON THE VM'S LOOPBACK ADAPTER.  VM ONLY, ADMINISTRATOR window.

Part 2 of the VM-wide connection logging (see netwatch.py).  After setup_net_vm.bat, a connection to any address waits on
the loopback adapter (state SYN_SENT; the adapter has no cable, the packet goes nowhere).  This helper reads the TCP table
5 times a second; when such a waiting connection belongs to a program started from C:\real or C:\promptprobe (the samples,
never Windows' own services), it adds the remote address to the loopback adapter (netsh, "active" store: gone after a
reboot / snapshot revert).  From then on the address belongs to the VM, so the next connection to it reaches our server
(run_loop.py starts a listener there) and still cannot leave the VM.

VERSION 2 (2026-12-09, tag net-frozen-v2): also UDP.  Once a second it reads Windows' connection audit (Security events
5156, switched on by setup_net_vm.bat) for the last 20 s.  An outbound UDP send of a program from C:\real or C:\promptprobe
to a candidate address is logged as "udp_seen" (time, process, address, port; run_loop.py reads these lines) and its
address is put on the loopback adapter like a TCP one.  At start it sends ONE UDP datagram itself to 203.0.113.7:9 (a
documentation address; the packet waits on the cable-less loopback adapter) and reports whether the audit recorded it
("udp_audit": ok / NOT SEEN), so a session knows before it starts whether UDP can be seen at all.

It only ever ADDS /32 addresses to the "Microsoft KM-TEST Loopback Adapter" (at most 32), it never removes anything or
touches another adapter, and it refuses to run outside a VMware VM.  Every action is printed and written to
C:\promptprobe_net\helper_log.jsonl; C:\promptprobe_net\helper_alive.txt is rewritten every 5 s (run_loop.py checks it).

    (Administrator command prompt, leave it open during the session; Ctrl+C to stop)
    python -I C:\promptprobe\real\final\real\net_helper.py
"""
import ctypes
import datetime
import ipaddress
import json
import os
import socket
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "vm"))
import netwatch                                          # noqa: E402
import run_all                                           # noqa: E402  (frozen runner: is_vmware_vm)

ROOTS = (r"c:\real" + "\\", r"c:\promptprobe" + "\\")    # programs started from here are samples / stand-ins
MAX_ADDED = 32


def image_path(pid):
    """Full path of a process's program file (lower case), '' if it cannot be read."""
    k32 = ctypes.windll.kernel32
    k32.OpenProcess.restype = ctypes.c_void_p
    h = k32.OpenProcess(0x1000, False, pid)              # PROCESS_QUERY_LIMITED_INFORMATION
    if not h:
        return ""
    h = ctypes.c_void_p(h)
    try:
        buf, n = ctypes.create_unicode_buffer(1024), ctypes.c_ulong(1024)
        if k32.QueryFullProcessImageNameW(h, 0, buf, ctypes.byref(n)):
            return buf.value.lower()
        return ""
    finally:
        k32.CloseHandle(h)


def loopback_adapter():
    out = subprocess.run(["powershell", "-NoProfile", "-Command",
                          "Get-NetAdapter | Where-Object { $_.InterfaceDescription -like '*KM-TEST Loopback*' } | "
                          "Select-Object -First 1 -ExpandProperty Name"], capture_output=True, text=True).stdout.strip()
    return out


def log(entry):
    entry["time"] = datetime.datetime.now().isoformat(timespec="milliseconds")
    print("[net_helper] " + json.dumps(entry), flush=True)
    with open(os.path.join(netwatch.HELPER_DIR, "helper_log.jsonl"), "a", encoding="utf-8") as f:
        f.write(json.dumps(entry) + "\n")


def add_address(alias, ip):
    ipaddress.IPv4Address(ip)                             # only a plain IPv4 address ever reaches netsh
    r = subprocess.run(["netsh", "interface", "ipv4", "add", "address", "name=" + alias, "address=" + ip,
                        "mask=255.255.255.255", "store=active", "skipassource=true"], capture_output=True, text=True)
    deadline = time.time() + 8
    while time.time() < deadline and not netwatch.is_local(ip):
        time.sleep(0.2)
    return netwatch.is_local(ip), (r.stdout + r.stderr).strip()


def audit_events(seconds=20):
    """Outbound 5156 events of the last `seconds` (wevtutil; admin only)."""
    q = "*[System[(EventID=5156) and TimeCreated[timediff(@SystemTime) <= %d]]]" % (seconds * 1000)
    xml = subprocess.run(["wevtutil", "qe", "Security", "/q:" + q, "/f:xml"], capture_output=True, text=True,
                         errors="replace").stdout
    return [e for e in netwatch.parse_5156(xml) if e["outbound"]]


def udp_self_test():
    """Send one datagram to the documentation address and look for our own 5156 UDP event (at most 8 s)."""
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.sendto(b"PROMPTPROBE UDP AUDIT SELF-TEST", (netwatch.TEST_ADDR, 9))
    except OSError as e:
        return "send failed (%s)" % e
    finally:
        s.close()
    deadline = time.time() + 8
    while time.time() < deadline:
        for e in audit_events(30):
            if e["proto"] == "udp" and e["remote_ip"] == netwatch.TEST_ADDR and e["pid"] == os.getpid():
                return "ok"
        time.sleep(1)
    return "NOT SEEN"


def main():
    ok, maker = run_all.is_vmware_vm()
    if not ok:
        sys.exit("REFUSING: not a VMware VM (%s). net_helper.py runs only in the analysis VM." % maker)
    if not ctypes.windll.shell32.IsUserAnAdmin():
        sys.exit("Please run this in an ADMINISTRATOR command prompt (adding an address needs admin rights).")
    alias = loopback_adapter()
    if not alias:
        sys.exit("NO LOOPBACK ADAPTER FOUND (Microsoft KM-TEST Loopback Adapter). Use the 'before loop' snapshot.")
    os.makedirs(netwatch.HELPER_DIR, exist_ok=True)
    log({"event": "start", "adapter": alias, "roots": ROOTS})
    log({"event": "udp_audit", "result": udp_self_test()})
    added, refused, beat, seen_rec, audit_t = {}, set(), 0.0, set(), 0.0
    while True:
        try:
            if time.time() - beat > 5:
                with open(netwatch.HELPER_ALIVE, "w") as f:
                    f.write(datetime.datetime.now().isoformat())
                beat = time.time()
            for lip, lport, rip, rport, state, pid in netwatch.tcp_table():
                if state != "SYN_SENT" or rip in added or not netwatch.is_candidate(rip) or netwatch.is_local(rip):
                    continue
                path = image_path(pid)
                if not path.startswith(ROOTS):
                    if (rip, path) not in refused:            # Windows' own services: logged once, never added
                        refused.add((rip, path))
                        log({"event": "ignored", "remote": "%s:%d" % (rip, rport), "pid": pid, "image": path or "?"})
                    continue
                if len(added) >= MAX_ADDED:
                    log({"event": "limit", "remote": "%s:%d" % (rip, rport)})
                    continue
                done, msg = add_address(alias, rip)
                added[rip] = done
                log({"event": "added" if done else "add_failed", "remote": "%s:%d" % (rip, rport), "pid": pid,
                     "image": path, "netsh": msg})
            if time.time() - audit_t > 1.0:                   # v2: UDP sends from Windows' connection audit
                audit_t = time.time()
                for e in audit_events():
                    if e["record"] in seen_rec or e["proto"] != "udp" or not netwatch.is_candidate(e["remote_ip"]):
                        continue
                    seen_rec.add(e["record"])
                    if not e["image"].startswith(ROOTS):
                        continue
                    rip = e["remote_ip"]
                    log({"event": "udp_seen", "remote": "%s:%d" % (rip, e["remote_port"]), "pid": e["pid"],
                         "image": e["image"], "event_utc": e["utc"], "record": e["record"]})
                    if rip not in added and not netwatch.is_local(rip) and len(added) < MAX_ADDED:
                        done, msg = add_address(alias, rip)
                        added[rip] = done
                        log({"event": "added" if done else "add_failed", "remote": "%s:%d" % (rip, e["remote_port"]),
                             "pid": e["pid"], "image": e["image"], "netsh": msg, "proto": "udp"})
            time.sleep(0.2)
        except KeyboardInterrupt:
            log({"event": "stop", "added": sorted(added)})
            return
        except OSError as e:
            log({"event": "error", "error": str(e)})
            time.sleep(1)


if __name__ == "__main__":
    main()
