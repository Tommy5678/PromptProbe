r"""netwatch.py - VM-WIDE CONNECTION LOGGING (2026-12-08), shared by the runner, the server and the VM helper.

Why?  Our fake server only sees what a sample sends to a HOST NAME (the hosts file points provider names to 127.0.0.1).
A sample that connects to a hard-coded IP address is invisible:
  * LameHug d6af uploads with SFTP to 144.126.202.227:22 -> "WinError 10051 unreachable network", nothing logged;
  * PromptLock talks to 172.42.0.253 -> needed a hand-made address on a loopback adapter (setup_pl_vm.bat).

How (three small parts, all Python standard library, nothing installed):
  1. setup_net_vm.bat (once, admin): the VM's loopback adapter (no cable) becomes the default route.  A connection to ANY
     address now waits in state SYN_SENT (the packet goes nowhere) instead of failing at once, so it can be seen.
  2. net_helper.py (admin window, during the session): when a program started from C:\real or C:\promptprobe waits on an
     address, that address is added to the loopback adapter.  From then on it belongs to the VM: traffic to it stays inside.
  3. run_real.py / run_loop.py --netwatch (normal window): the TCP table is read 4 times a second (no admin needed); every
     connection of the sample's processes is recorded (address, port, state, process).  run_loop then starts a listener of
     real_server.py on the learned address and port (TLS, HTTP or raw: an SSH client's banner is logged) and repeats the run.

Limits: TCP only (UDP has no connection state to read), and a host NAME that does not resolve is still not seen (no DNS
in the VM; the hosts file covers the names we know).  This module only READS the TCP table; adding addresses is done by
net_helper.py.
"""
import ctypes
import ipaddress
import re
import socket
import struct
import threading
import time

# MIB_TCP_STATE values (Windows)
STATES = {1: "CLOSED", 2: "LISTEN", 3: "SYN_SENT", 4: "SYN_RCVD", 5: "ESTABLISHED", 6: "FIN_WAIT1", 7: "FIN_WAIT2",
          8: "CLOSE_WAIT", 9: "CLOSING", 10: "LAST_ACK", 11: "TIME_WAIT", 12: "DELETE_TCB"}
GATEWAY_NET = ipaddress.ip_network("10.66.0.0/24")     # our fake default-route network on the loopback adapter (setup_net_vm)
TEST_ADDR = "203.0.113.7"                              # TEST-NET-3 (documentation range): used by the setup self-check
HELPER_DIR = r"C:\promptprobe_net"                      # net_helper.py writes its heartbeat and log here (VM only)
HELPER_ALIVE = HELPER_DIR + r"\helper_alive.txt"
EXTRA_CANDIDATES = set()                             # laptop selftest only: loopback addresses treated like remote ones


def tcp_table():
    """[(local ip, local port, remote ip, remote port, state name, pid)] of all IPv4 TCP connections (GetExtendedTcpTable,
    TCP_TABLE_OWNER_PID_ALL).  Works without admin rights."""
    iphlp = ctypes.windll.iphlpapi
    size = ctypes.c_ulong(0)
    iphlp.GetExtendedTcpTable(None, ctypes.byref(size), False, socket.AF_INET, 5, 0)
    for _ in range(5):
        buf = ctypes.create_string_buffer(size.value + 4096)
        size = ctypes.c_ulong(len(buf))
        rc = iphlp.GetExtendedTcpTable(buf, ctypes.byref(size), False, socket.AF_INET, 5, 0)
        if rc == 0:
            break
        if rc != 122:                                  # 122 = buffer too small (the table grew): try again
            raise OSError("GetExtendedTcpTable failed (%d)" % rc)
    else:
        raise OSError("GetExtendedTcpTable: table keeps growing")
    n = struct.unpack_from("<I", buf, 0)[0]
    rows = []
    for i in range(n):                                 # MIB_TCPROW_OWNER_PID = 6 DWORDs
        state, lip, lport, rip, rport, pid = struct.unpack_from("<IIIIII", buf, 4 + 24 * i)
        rows.append((socket.inet_ntoa(struct.pack("<I", lip)), socket.ntohs(lport & 0xFFFF),
                     socket.inet_ntoa(struct.pack("<I", rip)), socket.ntohs(rport & 0xFFFF), STATES.get(state, str(state)), pid))
    return rows


class _PE32(ctypes.Structure):
    _fields_ = [("dwSize", ctypes.c_ulong), ("cntUsage", ctypes.c_ulong), ("th32ProcessID", ctypes.c_ulong),
                ("th32DefaultHeapID", ctypes.c_size_t), ("th32ModuleID", ctypes.c_ulong), ("cntThreads", ctypes.c_ulong),
                ("th32ParentProcessID", ctypes.c_ulong), ("pcPriClassBase", ctypes.c_long), ("dwFlags", ctypes.c_ulong),
                ("szExeFile", ctypes.c_wchar * 260)]


def process_parents():
    """{pid: (parent pid, image name lower case)} of all running processes (CreateToolhelp32Snapshot; no admin needed)."""
    k32 = ctypes.windll.kernel32
    k32.CreateToolhelp32Snapshot.restype = ctypes.c_void_p
    snap = k32.CreateToolhelp32Snapshot(2, 0)          # TH32CS_SNAPPROCESS
    if not snap or snap == ctypes.c_void_p(-1).value:
        raise OSError("CreateToolhelp32Snapshot failed")
    out, e = {}, _PE32()
    e.dwSize = ctypes.sizeof(_PE32)
    try:
        ok = k32.Process32FirstW(ctypes.c_void_p(snap), ctypes.byref(e))
        while ok:
            out[e.th32ProcessID] = (e.th32ParentProcessID, e.szExeFile.lower())
            ok = k32.Process32NextW(ctypes.c_void_p(snap), ctypes.byref(e))
    finally:
        k32.CloseHandle(ctypes.c_void_p(snap))
    return out


def descendants(root, parents):
    """The root pid and every pid whose parent chain leads to it (parents: {pid: (ppid, name)}, collected over the run so
    that processes which already ended still count)."""
    tree, changed = {root}, True
    while changed:
        changed = False
        for pid, (ppid, _) in parents.items():
            if pid not in tree and ppid in tree and pid != ppid:
                tree.add(pid)
                changed = True
    return tree


def is_candidate(ip):
    """True for an address a sample might hard-code: IPv4, not loopback / unspecified / link-local / multicast / broadcast,
    not our own gateway network.  Private ranges are allowed (a sample may use 192.168.x.x)."""
    if ip in EXTRA_CANDIDATES:
        return True
    try:
        a = ipaddress.IPv4Address(ip)
    except ValueError:
        return False
    return not (a.is_loopback or a.is_unspecified or a.is_link_local or a.is_multicast or a.is_reserved
                or ip == "255.255.255.255" or a in GATEWAY_NET)


def is_local(ip):
    """True if the address belongs to this machine (we can bind to it)."""
    try:
        s = socket.socket()
        try:
            s.bind((ip, 0))
        finally:
            s.close()
        return True
    except OSError:
        return False


class Watcher(threading.Thread):
    """Reads the TCP table every `interval` seconds and keeps the FIRST sighting of every (pid, remote ip, remote port) whose
    remote address is a candidate.  States are collected per connection (e.g. SYN_SENT, then ESTABLISHED).  The process
    list (pid -> parent) is collected too, so that connections can be given to the sample's process TREE afterwards
    (Windows' own background services also connect once a default route exists; they must not count)."""

    def __init__(self, interval=0.25):
        super().__init__(daemon=True)
        self.interval, self.stop, self.t0 = interval, threading.Event(), time.time()
        self.seen = {}                                 # (pid, rip, rport) -> {"first_s": .., "states": [..]}
        self.parents = {}                              # pid -> (ppid, name), first sighting kept (pids are reused later)
        self.initial = None                            # pids already running at the first poll: never part of the tree
        self.errors = 0

    def poll(self):
        try:
            procs = process_parents()
            if self.initial is None:
                self.initial = set(procs)
            for pid, v in procs.items():
                self.parents.setdefault(pid, v)
            for lip, lport, rip, rport, state, pid in tcp_table():
                if not is_candidate(rip):
                    continue
                e = self.seen.setdefault((pid, rip, rport), {"first_s": round(time.time() - self.t0, 2), "states": []})
                if state not in e["states"]:
                    e["states"].append(state)
        except OSError:
            self.errors += 1

    def run(self):
        while not self.stop.is_set():
            self.poll()
            self.stop.wait(self.interval)

    def connections(self, root):
        """Sightings of the process tree of `root` (the sample's pid), as JSON-ready dicts sorted by time."""
        # an old process whose (dead) parent's pid was reused by the sample would look like its child: skip what ran before
        pids = descendants(root, {p: v for p, v in self.parents.items() if p not in (self.initial or set())})
        out = []
        for (pid, rip, rport), e in self.seen.items():
            if pid in pids:
                out.append({"remote": "%s:%d" % (rip, rport), "ip": rip, "port": rport, "pid": pid,
                            "process": self.parents.get(pid, (0, "?"))[1], "first_s": e["first_s"], "states": e["states"]})
        return sorted(out, key=lambda c: (c["first_s"], c["remote"]))


# ---- v2 (2026-12-09): UDP from Windows' own connection audit (Security event 5156, turned on by setup_net_vm.bat) ----
# A UDP send has no connection state in any table a normal user can read, but Windows' filtering platform records every
# permitted outbound "connection" (TCP and UDP) with process, destination and protocol.  Only administrators may read the
# Security log, so net_helper.py (admin window) does it and writes "udp_seen" lines that run_loop.py reads.
EV_RE = re.compile(r"<Event .*?</Event>", re.S)
EV_FIELD = re.compile(r"<Data Name='(\w+)'>([^<]*)</Data>")
EV_ID = re.compile(r"<EventID>(\d+)</EventID>")
EV_REC = re.compile(r"<EventRecordID>(\d+)</EventRecordID>")
EV_TIME = re.compile(r"SystemTime='([^']+)'")
OUTBOUND = "%%14593"
DEVICE = re.compile(r"(?i)^\\device\\harddiskvolume\d+\\")


def device_to_dos(path):
    """\\device\\harddiskvolume3\\real\\x.exe -> c:\\real\\x.exe (the VM has one disk, C:)."""
    return DEVICE.sub("c:\\\\", path or "").lower()


def parse_5156(xml):
    """[{record, utc, pid, image, remote_ip, remote_port, proto, outbound}] from wevtutil /f:xml output (5156 / 5157)."""
    out = []
    for ev in EV_RE.findall(xml or ""):
        d = dict(EV_FIELD.findall(ev))
        rec, eid, t = EV_REC.search(ev), EV_ID.search(ev), EV_TIME.search(ev)
        try:
            port = int(d.get("DestPort", "0") or 0)
            pid = int(d.get("ProcessID", "0") or 0)
        except ValueError:
            continue
        out.append({"record": int(rec.group(1)) if rec else 0, "event": int(eid.group(1)) if eid else 0,
                    "utc": t.group(1) if t else "", "pid": pid, "image": device_to_dos(d.get("Application", "")),
                    "remote_ip": d.get("DestAddress", ""), "remote_port": port,
                    "proto": {"6": "tcp", "17": "udp"}.get(d.get("Protocol", ""), d.get("Protocol", "")),
                    "outbound": d.get("Direction") == OUTBOUND})
    return out


# ---- what the server does with a learned port: the first bytes the client sends tell the protocol ----
HTTP_METHODS = (b"GET ", b"POST", b"PUT ", b"HEAD", b"DELE", b"OPTI", b"PATC", b"CONN")


def sniff(first):
    """'tls', 'http', 'ssh', 'none' (client sent nothing) or 'raw', from the first bytes a client sent."""
    if not first:
        return "none"
    if first[:1] == b"\x16":
        return "tls"
    if first[:4] in HTTP_METHODS:
        return "http"
    if first[:4] == b"SSH-":
        return "ssh"
    return "raw"


def printable(data, limit=300):
    """First bytes as text, unprintable bytes as \\xNN (for the log; the full size and SHA-256 are logged separately)."""
    out = []
    for b in data[:limit]:
        out.append(chr(b) if 32 <= b < 127 else ("\\n" if b == 10 else "\\r" if b == 13 else "\\x%02x" % b))
    return "".join(out)


if __name__ == "__main__":                             # quick look (read only): the current candidate connections
    for row in tcp_table():
        if is_candidate(row[2]):
            print(row)
