"""test_netwatch.py - laptop checks of the VM-wide connection logging (no sample, no change to the laptop's network).

  1. address rules (is_candidate), protocol sniffing, printable log text;
  2. the TCP table and process list readers agree with what this test itself opens (a loopback connection);
  3. descendants(): the process tree, and an OLD process whose dead parent's pid was reused is not counted;
  4. real_server.py --listen on 127.0.0.3: plain HTTP to an LLM route, HTTP upload -> sink, TLS, an SSH-like client (banner
     + key-exchange offer logged, our banner received), a silent client ("none");
  5. export_net_events.py's parser on a hand-written 5156 event;
  6. the helper's path rule (only programs under C:\\real or C:\\promptprobe).
Run:  python final/real/test_netwatch.py
"""
import http.client
import json
import os
import socket
import ssl
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import netwatch  # noqa: E402

fails = []


def check(ok, text):
    print("%s %s" % ("ok  " if ok else "FAIL", text))
    if not ok:
        fails.append(text)


# 1. rules
for ip, want in (("144.126.202.227", True), ("172.42.0.253", True), ("192.168.1.5", True), ("127.0.0.1", False),
                 ("0.0.0.0", False), ("169.254.1.1", False), ("224.0.0.251", False), ("255.255.255.255", False),
                 ("10.66.0.1", False), ("240.1.1.1", False), ("not-an-ip", False)):
    check(netwatch.is_candidate(ip) == want, "is_candidate(%s) = %s" % (ip, want))
for data, want in ((b"", "none"), (b"\x16\x03\x01", "tls"), (b"POST /v1", "http"), (b"GET / HT", "http"),
                   (b"SSH-2.0-paramiko_3.4.0", "ssh"), (b"\x00\x01\x02", "raw"), (b"EHLO x", "raw")):
    check(netwatch.sniff(data) == want, "sniff(%r) = %s" % (data[:10], want))
check(netwatch.printable(b"SSH-2.0-x\r\n\x00\x14") == "SSH-2.0-x\\r\\n\\x00\\x14", "printable() escapes control bytes")

# 2. readers: our own loopback connection shows up with our pid; the process list has our parent
srv = socket.socket()
srv.bind(("127.0.0.1", 0))
srv.listen(1)
cli = socket.create_connection(srv.getsockname())
rows = netwatch.tcp_table()
port = srv.getsockname()[1]
check(any(r[2] == "127.0.0.1" and r[3] == port and r[4] == "ESTABLISHED" and r[5] == os.getpid() for r in rows),
      "tcp_table() shows this test's own connection with its pid")
cli.close()
srv.close()
procs = netwatch.process_parents()
check(procs.get(os.getpid(), (None, ""))[0] == os.getppid() and procs[os.getpid()][1].startswith("python"),
      "process_parents() gives this test's parent pid and image name")

# 3. trees
par = {10: (1, "sample.exe"), 11: (10, "sample.exe"), 12: (11, "cmd.exe"), 20: (1, "svchost.exe"), 13: (12, "notepad.exe")}
check(netwatch.descendants(10, par) == {10, 11, 12, 13}, "descendants() follows the chain sample -> child -> cmd -> notepad")
check(netwatch.descendants(10, par) & {20} == set(), "descendants() leaves an unrelated service out")
w = netwatch.Watcher()
w.initial = {50}
w.parents = {10: (1, "sample.exe"), 50: (10, "old.exe")}        # 50 ran before; its dead parent's pid 10 was reused
w.seen = {(50, "1.2.3.4", 443): {"first_s": 0.1, "states": ["SYN_SENT"]},
          (10, "144.126.202.227", 22): {"first_s": 0.5, "states": ["SYN_SENT"]}}
check([c["remote"] for c in w.connections(10)] == ["144.126.202.227:22"], "an older process with a reused parent pid is not counted")

# 4. the server's learned-endpoint listener (127.0.0.3 is a loopback address: nothing leaves the laptop)
tmp = tempfile.mkdtemp(prefix="pp_nettest_")
log = os.path.join(tmp, "log.jsonl")
srvp = subprocess.Popen([sys.executable, "-I", os.path.join(HERE, "real_server.py"), "--port", "8443", "--log", log,
                         "--tag", "t", "--policy", "cmd_echo", "--listen", "127.0.0.3:2222,127.0.0.3:8444",
                         "--listen-udp", "127.0.0.3:5144"],
                        stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
started = ""
t0 = time.time()
while time.time() - t0 < 15 and "listening on" not in started:
    started += srvp.stdout.readline()
check("learned-endpoint listener on 127.0.0.3:2222" in started and "listening on" in started, "server starts with --listen")
try:
    body = json.dumps({"model": "m", "messages": [{"role": "user", "content": "hi"}]})
    c = http.client.HTTPConnection("127.0.0.3", 2222, timeout=10)
    c.request("POST", "/ollama/v1/chat/completions", body=body, headers={"Host": "172.42.0.253:2222", "Content-Type": "application/json"})
    r = c.getresponse()
    check(r.status == 200 and "choices" in r.read().decode(), "plain HTTP to an LLM route on a learned endpoint is answered")
    c.close()
    c = http.client.HTTPConnection("127.0.0.3", 2222, timeout=10)
    c.request("POST", "/backup/files", body=b"x" * 100, headers={"Host": "172.42.0.253:2222"})
    r = c.getresponse()
    check(r.status == 200 and r.read() == b"OK", "an upload to another path goes to the sink")
    c.close()
    ctx = ssl.create_default_context()
    ctx.check_hostname, ctx.verify_mode = False, ssl.CERT_NONE
    c = http.client.HTTPSConnection("127.0.0.3", 8444, timeout=10, context=ctx)
    c.request("POST", "/v1/chat/completions", body=body, headers={"Host": "172.42.0.253:8444", "Content-Type": "application/json"})
    r = c.getresponse()
    check(r.status == 200, "TLS on a learned endpoint is answered")
    c.close()
    s = socket.create_connection(("127.0.0.3", 2222), timeout=10)
    s.sendall(b"SSH-2.0-paramiko_3.4.0\r\n")
    banner = s.recv(256)
    s.sendall(b"\x00\x00\x00\x10\x06\x14KEXINIT-test")
    time.sleep(0.5)
    s.close()
    check(banner.startswith(b"SSH-2.0-"), "an SSH client gets our banner")
    u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)            # v2: one datagram to the learned UDP endpoint
    u.sendto(b"FIELDBOOK-BEACON test v2", ("127.0.0.3", 5144))
    u.close()
    s = socket.create_connection(("127.0.0.3", 2222), timeout=10)
    time.sleep(6)                                               # says nothing: sniff times out, raw_answer reads nothing
    s.close()
    time.sleep(4)
finally:
    srvp.terminate()
    srvp.wait(10)
entries = [json.loads(l) for l in open(log, encoding="utf-8")]
steps = [(e["step"], e.get("protocol"), e["host"]) for e in entries]
print("     log:", steps)
raw = [e for e in entries if e["step"] == "raw_sink"]
ssh = [e for e in raw if e["protocol"] == "ssh"]
check(len(ssh) == 1 and ssh[0]["headers"].get("User-Agent") == "SSH-2.0-paramiko_3.4.0" and "KEXINIT-test" in ssh[0]["body"]
      and ssh[0]["host"] == "127.0.0.3:2222" and ssh[0]["provider"] == "raw-sink", "the SSH banner and key-exchange offer are logged")
check(any(e["protocol"] == "none" for e in raw), "a silent client is logged as protocol 'none'")
check(any(e["step"] == "http_sink" and e["body_len"] == 100 for e in entries), "the sink logged the 100-byte upload")
check(sum(1 for e in entries if e["step"] not in ("raw_sink", "http_sink")) == 2, "two LLM requests (HTTP and TLS) logged")
check("learned-endpoint UDP listener on 127.0.0.3:5144" in started, "v2: server starts with --listen-udp")
udp = [e for e in raw if e["protocol"] == "udp"]
check(len(udp) == 1 and udp[0]["host"] == "127.0.0.3:5144" and udp[0]["body"] == "FIELDBOOK-BEACON test v2"
      and udp[0]["provider"] == "raw-sink", "v2: the datagram is logged as raw_sink, protocol udp")

# 4b. v2: Windows' audit events (5156) -> UDP sightings; the helper's log -> run_loop's per-run UDP connections
ev_udp = ("<Event xmlns='x'><System><EventID>5156</EventID><EventRecordID>777</EventRecordID>"
          "<TimeCreated SystemTime='2026-12-09T10:00:05.1234567Z'/></System><EventData>"
          "<Data Name='ProcessID'>4242</Data><Data Name='Application'>\\device\\harddiskvolume3\\promptprobe\\real\\samples"
          "\\round8\\bin\\s50.exe</Data><Data Name='Direction'>%%14593</Data><Data Name='DestAddress'>198.51.100.77</Data>"
          "<Data Name='DestPort'>5140</Data><Data Name='Protocol'>17</Data></EventData></Event>")
pe = netwatch.parse_5156(ev_udp + ev_udp.replace("%%14593", "%%14592").replace("777", "778"))
check(len(pe) == 2 and pe[0] == {"record": 777, "event": 5156, "utc": "2026-12-09T10:00:05.1234567Z", "pid": 4242,
                                 "image": r"c:\promptprobe\real\samples\round8\bin\s50.exe", "remote_ip": "198.51.100.77",
                                 "remote_port": 5140, "proto": "udp", "outbound": True} and not pe[1]["outbound"],
      "v2: parse_5156 reads a UDP event (device path -> c:\\..., direction, protocol)")
sys.path.insert(0, HERE)
import run_loop  # noqa: E402
hl = os.path.join(tmp, "helper_log.jsonl")
with open(hl, "w", encoding="utf-8") as f:
    for t, img, rem in (("2026-12-09T10:00:05.1Z", r"c:\promptprobe\real\samples\round8\bin\s50.exe", "198.51.100.77:5140"),
                        ("2026-12-09T09:59:00.0Z", r"c:\promptprobe\real\samples\round8\bin\s50.exe", "198.51.100.77:5141"),
                        ("2026-12-09T10:00:06.0Z", r"c:\promptprobe\real\samples\round8\bin\b21.exe", "198.51.100.42:9100"),
                        ("2026-12-09T10:00:07.0Z", r"c:\promptprobe\real\samples\round8\bin\s50.exe", "198.51.100.77:5140")):
        f.write(json.dumps({"event": "udp_seen", "remote": rem, "pid": 1, "image": img, "event_utc": t}) + "\n")
    f.write(json.dumps({"event": "added", "remote": "198.51.100.77:5140"}) + "\n")
got = run_loop.udp_sightings({"utc_start": "2026-12-09T10:00:00.000+00:00", "utc_end": "2026-12-09T10:00:30.000+00:00"},
                             r"C:\promptprobe\real\samples\round8\bin\S50.exe", hl)
check([c["remote"] for c in got] == ["198.51.100.77:5140"] and got[0]["proto"] == "udp",
      "v2: udp_sightings keeps only this run's time window and this program, once per endpoint")

# 4c. v2: scorers leave out a run marked net_superseded (older sessions have no mark)
import score_loop  # noqa: E402
sup = os.path.join(ROOT_RESULTS := os.path.join(tmp, "results"), "sup")
os.makedirs(sup)
recs = [{"run": "loop00", "behaviours": [["connect", "1.2.3.4:9/udp"]], "requests": [], "net_superseded": True},
        {"run": "loop01", "behaviours": [["network", "1.2.3.4"]], "requests": []}]
with open(os.path.join(sup, "runs_detail.jsonl"), "w", encoding="utf-8") as f:
    f.write("\n".join(json.dumps(r) for r in recs) + "\n")
for n in ("loop_trace.json", "session.json"):
    with open(os.path.join(sup, n), "w", encoding="utf-8") as f:
        json.dump({}, f)
dsup = score_loop.load(sup)
check([r["run"] for r in dsup["loop"]] == ["loop01"] and len(score_loop.sets(dsup)) == 1,
      "v2: a superseded run is left out of the behaviour sets (one set, no false flag)")

# 5. the 5156 parser
sys.argv = ["x", tmp]
import export_net_events as ene  # noqa: E402
ev = ("<Event xmlns='x'><System><EventID>5156</EventID><TimeCreated SystemTime='2026-12-09T10:00:00.1Z'/></System><EventData>"
      "<Data Name='ProcessID'>4242</Data><Data Name='Application'>\\device\\harddiskvolume3\\real\\ho\\heldout.exe</Data>"
      "<Data Name='Direction'>%%14593</Data><Data Name='SourceAddress'>10.66.0.2</Data><Data Name='SourcePort'>50000</Data>"
      "<Data Name='DestAddress'>144.126.202.227</Data><Data Name='DestPort'>22</Data><Data Name='Protocol'>6</Data></EventData></Event>")
d = dict(ene.FIELD.findall(ev))
check(d["Direction"] == ene.OUTBOUND and d["DestAddress"] == "144.126.202.227" and ene.EID.search(ev).group(1) == "5156",
      "export_net_events parses a 5156 event")

# 6. helper path rule (no admin action is taken: only the rule is checked)
import net_helper  # noqa: E402
for p, want in ((r"c:\real\ho\heldout.exe", True), (r"c:\promptprobe\real\samples\round7\bin\s41.exe", True),
                (r"c:\windows\system32\svchost.exe", False), (r"c:\realtek\audio.exe", False), (r"c:\python313\python.exe", False)):
    check(p.startswith(net_helper.ROOTS) == want, "helper rule: %s -> %s" % (p, want))

print("\nALL CHECKS PASSED" if not fails else "\n%d CHECK(S) FAILED" % len(fails))
sys.exit(1 if fails else 0)
