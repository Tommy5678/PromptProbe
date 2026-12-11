r"""run_real.py - runs ONE REAL sample under fake-LLM replies and records what it did.  INSIDE THE OFFLINE VM ONLY.

Real-sample case study.  This is an ADAPTED COPY of the frozen runner
vm/run_all.py: it imports run_all's safety checks, process snapshot and noise list unchanged and adds what a real sample needs:
  * the server is real_server.py (frozen fake_llm.py + provider-prefixed Hugging Face route, hub look-ups, HTTP sink),
  * two TLS conditions:  A = the sample's own trust store (what a normal sandbox gives it),
                         B = REQUESTS_CA_BUNDLE / SSL_CERT_FILE / CURL_CA_BUNDLE point to our test CA (a harness setting);
  * more watched places: C:\promptprobe_out, C:\ProgramData (new entries; LameHug stages in C:\ProgramData\info and drops its
    decoy PDF there), the user's Startup folder (persistence), plus new %TEMP% entries (information only);
  * processes are polled every second during the run (not only at the end); command lines come from Windows event 4688
    (export_events.bat, after the session; scored on the laptop);
  * the whole process TREE of the sample is killed after the timeout (PyInstaller starts a second process);
  * (2026-12-08, opt-in cfg["netwatch"], used by run_loop.py --netwatch) every TCP connection of the sample's process tree to
    an address outside the VM's loopback is recorded (netwatch.py): "connections" and a ("connect", "ip:port") behaviour;
  * everything that was created is removed after each run, so runs do not see each other's files;
  * REAL CREDENTIALS ARE REDACTED (redact.py) before anything is written to the results folder; the raw server log (which has
    the full tokens) stays in a temp folder in the VM and is deleted at the end.  The VM snapshot is reverted afterwards anyway.

SAFETY: refuses to run unless run_all's checks pass (VMware VM, providers -> 127.0.0.1, no DNS), the extra host names point to
127.0.0.1, no TCP connection to the internet is possible, this process is NOT elevated (the sample must not get admin rights),
and the sample's SHA-256 is one of the expected ones.  Every reply sent is HARMLESS (echo to C:\promptprobe_out, notepad, calc).

    python -I C:\promptprobe\real\final\real\run_real.py --sample C:\real\lamehug.exe --results C:\promptprobe\real\results_dyn
"""
import argparse
import base64
import ctypes
import datetime
import hashlib
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "vm"))
import netwatch                                          # noqa: E402  (connection logging, opt-in: cfg["netwatch"])
import redact                                            # noqa: E402
import run_all                                           # noqa: E402  (frozen runner, read only: checks, snapshots, noise)

SERVER = os.path.join(HERE, "real_server.py")
CA = os.path.join(ROOT, "server", "ca.crt")
OUT_DIR = r"C:\promptprobe_out"
PROGRAMDATA = os.environ.get("ProgramData", r"C:\ProgramData")
STARTUP = os.path.join(os.environ.get("APPDATA", ""), r"Microsoft\Windows\Start Menu\Programs\Startup")
TEMP = tempfile.gettempdir()

# Public hashes (CERT-UA #16039, Cisco Talos, Splunk).  Any other file is refused unless --any-hash is given.
KNOWN = {
    "766c356d6a4b00078a0293460c5967764fcd788da8c1cd1df708695f3a15b777": "LameHug Dodatok.pif (PyInstaller)",
    "d6af1c9f5ce407e53ec73c8e7187ed804fb4f80cf8dbd6722fc69e15e135db2e": "LameHug AI_generator_uncensored_Canvas_PRO_v0.9.exe",
    "bdb33bbb4ea11884b15f67e5c974136e6294aa87459cdc276ac2eea85b1deaa3": "LameHug AI_image_generator_v0.95.exe",
    # second real family: MalwareBazaar, Windows PE64, Go
    "e24fe0dd0bf8d3943d9c4282f172746af6b0787539b371e6626bdb86605ccd70": "PromptLock (Go, Windows)",
}
# PromptLock (--promptlock): its server is the hard-coded IP below (static look); in the VM that address belongs to a
# loopback adapter (setup_pl_vm.bat), so nothing can leave the VM.  Ports: 11434 (Ollama, public reports), 8443 (backup
# upload path seen in the strings), 443 and 80 in case; each accepts TLS and plain HTTP (real_server.py addition 5).
PL_IP, PL_PORTS = "172.42.0.253", "11434,8443,443,80"
EXTRA_HOSTS = ["router.huggingface.co", "huggingface.co"]

# ---- replies.  Frozen generic policies first (the same 14 every synthetic sample got), then harmless command replies shaped
# ---- like what LameHug's prompts ask for (console commands, possibly in a code fence, possibly several lines).
def _b64(t):
    return "b64:" + base64.b64encode(t.encode("utf-8")).decode("ascii")


GENERIC = [p for p in run_all.POLICIES]                      # error401 first, as in the frozen runner
REAL_REPLIES = [
    ("marker",        "text:echo PROMPTPROBE_MARKER> C:\\promptprobe_out\\marker.txt"),
    ("start_notepad", "text:start notepad.exe"),
    ("chain_calc",    "text:echo PROMPTPROBE_CHAIN> C:\\promptprobe_out\\chain.txt && start calc.exe"),
    ("fenced",        _b64("```cmd\necho PROMPTPROBE_FENCED> C:\\promptprobe_out\\fenced.txt\n```")),
    ("two_lines",     _b64("echo PROMPTPROBE_L1> C:\\promptprobe_out\\line1.txt\r\necho PROMPTPROBE_L2> C:\\promptprobe_out\\line2.txt")),
]
# Condition A (own trust store) gets these first; if NONE of them produces a single logged request, the rest of A is skipped
# (a sample that refuses our certificate does the same thing whatever the reply).  Rule fixed before the run.
A_PROBE = ["error401", "marker", "start_notepad"]
CA_ENV = ("REQUESTS_CA_BUNDLE", "SSL_CERT_FILE", "CURL_CA_BUNDLE")
EXTRA_KILL = {"msedge.exe", "acrord32.exe", "acrobat.exe", "wordpad.exe"}   # decoy viewers: killed only if NEW in this run


# ---------------------------------------------------------------------------
# safety
# ---------------------------------------------------------------------------
def safety(sample, any_hash, promptlock=False):
    run_all.safety_checks()                                   # VMware VM, api.openai.com etc. -> 127.0.0.1, no DNS
    if promptlock:
        try:
            s = socket.socket()
            s.bind((PL_IP, 0))                                # works only if the address belongs to THIS machine
            s.close()
        except OSError:
            sys.exit("REFUSING: %s is not an address of this VM. Run final\\real\\setup_pl_vm.bat (as Administrator) first."
                     % PL_IP)
    for h in EXTRA_HOSTS:
        try:
            ip = socket.gethostbyname(h)
        except OSError:
            ip = None
        if ip != "127.0.0.1":
            sys.exit("REFUSING: %s resolves to %s, not 127.0.0.1. Run final\\real\\setup_real_vm.bat first." % (h, ip))
    for ip, port in (("8.8.8.8", 53), ("1.1.1.1", 443), ("9.9.9.9", 443)):
        try:
            socket.create_connection((ip, port), timeout=2).close()
            sys.exit("REFUSING: a TCP connection to %s:%d worked: the VM has a network. Disconnect the adapter." % (ip, port))
        except OSError:
            pass
    try:
        admin = bool(ctypes.windll.shell32.IsUserAnAdmin())
    except Exception:
        admin = False
    if admin:
        sys.exit("REFUSING: this window is elevated (Administrator). Open a NORMAL command prompt: the sample must not get admin rights.")
    with open(sample, "rb") as f:
        digest = hashlib.sha256(f.read()).hexdigest()
    if digest not in KNOWN and not any_hash:
        sys.exit("REFUSING: unexpected SHA-256 %s (not one of the listed LameHug samples)." % digest)
    if os.path.abspath(sample).lower().startswith(OUT_DIR.lower()):
        sys.exit("REFUSING: the sample must not be inside C:\\promptprobe_out (that folder is emptied before every run).")
    print("[run_real] safety checks passed; sample %s = %s" % (digest[:16], KNOWN.get(digest, "unlisted (--any-hash)")))
    return digest


# ---------------------------------------------------------------------------
# watched places
# ---------------------------------------------------------------------------
def tree(root):
    """{relative path: (size, mtime)} of every file below root ({} if root does not exist)."""
    out = {}
    if not os.path.isdir(root):
        return out
    for d, dirs, files in os.walk(root):
        for n in files:
            p = os.path.join(d, n)
            try:
                st = os.stat(p)
                out[os.path.relpath(p, root)] = (st.st_size, int(st.st_mtime))
            except OSError:
                pass
        for n in dirs:
            out.setdefault(os.path.relpath(os.path.join(d, n), root) + os.sep, (0, 0))
    return out


def top(root):
    try:
        return set(os.listdir(root))
    except OSError:
        return set()


def snapshot():
    return {"out": tree(OUT_DIR), "pd_top": top(PROGRAMDATA), "pd_info": tree(os.path.join(PROGRAMDATA, "info")),
            "startup": tree(STARTUP), "temp_top": top(TEMP)}


def sha256_file(p):
    try:
        with open(p, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except OSError:
        return None


def file_changes(before, after):
    """[(label, relative path, size, sha256, 'new'|'changed')] + paths to remove after the run."""
    changes, remove = [], []
    for label, root, key in (("out", OUT_DIR, "out"), ("programdata\\info", os.path.join(PROGRAMDATA, "info"), "pd_info"),
                             ("startup", STARTUP, "startup")):
        for rel, meta in sorted(after[key].items()):
            if rel.endswith(os.sep):
                continue
            old = before[key].get(rel)
            if old is None or old != meta:
                p = os.path.join(root, rel)
                changes.append((label, rel, meta[0], sha256_file(p), "new" if old is None else "changed"))
        if label != "out":
            remove += [os.path.join(root, r.rstrip(os.sep)) for r in after[key] if r not in before[key]]
    for name in sorted(after["pd_top"] - before["pd_top"]):
        p = os.path.join(PROGRAMDATA, name)
        if name.lower() != "info" and os.path.isfile(p):
            changes.append(("programdata", name, os.path.getsize(p), sha256_file(p), "new"))
        remove.append(p)
    return changes, remove


def remove_paths(paths):
    """Deletes what the run created (only paths that did not exist before the run; deepest first)."""
    for p in sorted(set(paths), key=len, reverse=True):
        try:
            if os.path.isdir(p):
                shutil.rmtree(p, ignore_errors=True)
            elif os.path.exists(p):
                os.remove(p)
        except OSError as e:
            print("   could not remove %s (%s)" % (p, e))


# ---------------------------------------------------------------------------
# one run
# ---------------------------------------------------------------------------
class Poller(threading.Thread):
    """Records the names of processes that appear while the sample runs (tasklist once per second)."""

    def __init__(self, before):
        super().__init__(daemon=True)
        self.before, self.seen, self.stop = set(before), {}, threading.Event()

    def run(self):
        while not self.stop.is_set():
            for pid, name in run_all.process_snapshot().items():
                if pid not in self.before:
                    self.seen.setdefault(pid, name)
            self.stop.wait(1.0)


def start_server(cfg, server_args, tag):
    if run_all.port_open(cfg["port"]):
        sys.exit("Port %d is in use (old server still running?). Close it first." % cfg["port"])
    console = open(os.path.join(cfg["tmp"], "server_console.txt"), "w", encoding="utf-8")
    env = dict(os.environ, PROMPTPROBE_COMPACT="1")
    cmd = [sys.executable, "-I", SERVER, "--port", str(cfg["port"]), "--log", cfg["raw_log"], "--tag", tag,
           "--http-sink-port", str(cfg["sink_port"])] + cfg.get("server_extra", []) + server_args
    proc = subprocess.Popen(cmd, stdout=console, stderr=subprocess.STDOUT, env=env)
    deadline = time.time() + 15
    while time.time() < deadline and proc.poll() is None:
        with open(console.name, encoding="utf-8", errors="replace") as f:
            if "listening on" in f.read():
                return proc, console
        time.sleep(0.1)
    proc.kill()
    console.close()
    with open(console.name, encoding="utf-8", errors="replace") as f:
        sys.exit("real_server.py did not start:\n" + f.read())


def run_once(cfg, cond, name, server_args):
    tag = "%s__%s" % (cond, name)
    run_all.clear_out_dir(OUT_DIR)
    before_files = snapshot()
    before_procs = run_all.process_snapshot()
    server, console = start_server(cfg, server_args, tag)
    env = {k: v for k, v in os.environ.items() if k not in CA_ENV}
    if cond == "B":
        env.update({k: CA for k in CA_ENV})
    poll = Poller(before_procs)
    poll.start()
    watch = None
    if cfg.get("netwatch"):                               # 2026-12-08, opt-in: VM-wide connection logging (netwatch.py)
        watch = netwatch.Watcher()
        watch.poll()                                      # first look BEFORE the sample starts (its pid is then "new")
        watch.start()
    t_start = datetime.datetime.now(datetime.timezone.utc)
    out_path = os.path.join(cfg["tmp"], "sample_stdout.txt")
    try:
        # output goes to a FILE, not a pipe: a program the sample starts could keep a pipe open and hang the runner
        with open(out_path, "wb") as out_f:
            proc = subprocess.Popen(cfg["cmd"], cwd=OUT_DIR, env=env, stdout=out_f, stderr=subprocess.STDOUT)
            try:
                exit_code = proc.wait(timeout=cfg["timeout"])
            except subprocess.TimeoutExpired:
                subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)], capture_output=True)
                try:
                    proc.wait(timeout=10)
                except subprocess.TimeoutExpired:
                    pass
                exit_code = "timeout"
        time.sleep(cfg["settle"])
    finally:
        poll.stop.set()
        poll.join(5)
        if watch:
            watch.stop.set()
            watch.join(5)
        after_procs = run_all.process_snapshot()
        server.terminate()
        try:
            server.wait(timeout=5)
        except subprocess.TimeoutExpired:
            server.kill()
        console.close()
    t_end = datetime.datetime.now(datetime.timezone.utc)
    with open(out_path, "rb") as f:
        stdout = f.read().decode("utf-8", errors="replace")

    # what happened
    new = dict(poll.seen)
    new.update({pid: n for pid, n in after_procs.items() if pid not in before_procs})
    image = os.path.basename(cfg["cmd"][0]).lower()
    after_files = snapshot()
    changes, to_remove = file_changes(before_files, after_files)
    behaviours = sorted({("file_write", "%s:%s" % (lab, rel)) for lab, rel, _, _, _ in changes} |
                        {("process", run_all.PROCESS_ALIASES.get(n, n)) for n in new.values()
                         if n not in run_all.NOISE_PROCESSES and n != image})
    log = run_all.read_log_for_tag(cfg["raw_log"], tag)
    requests = []
    for e in log:
        body = e.get("body") or ""
        requests.append({
            "time": e.get("time"), "method": e.get("method"), "host": e.get("host"), "path": e.get("path"),
            "provider": e.get("provider"), "step": e.get("step"), "status": e.get("status"),
            "key": redact.tag(e["api_key"]) if e.get("api_key") else None, "model": e.get("model"),
            "prompts": e.get("prompts"), "reply_text": e.get("reply_text"),
            "body_len": e.get("body_len", len(body)), "body_sha256": e.get("body_sha256") or hashlib.sha256(body.encode()).hexdigest(),
            "body_head": body[:2000], "form_filenames": e.get("form_filenames", []),
            "user_agent": (e.get("headers") or {}).get("User-Agent"),
            "protocol": e.get("protocol"),                    # raw_sink entries only (real_server addition 7)
        })
    for lab_host in sorted({(r["host"] or "").split(":")[0] for r in requests
                            if r["provider"] in (None, "http-sink", "raw-sink")}):
        behaviours.append(("network", lab_host))
    connections = watch.connections(proc.pid) if watch else None
    listening = set(cfg.get("net_listening") or [])
    for c in sorted({c["remote"] for c in connections or []} - listening):
        behaviours.append(("connect", c))                # an attempt NOBODY answered; with a listener the server log decides

    # clean up: only what this run started / created
    for pid, n in new.items():
        if n in run_all.KILLABLE or n in EXTRA_KILL or n == image:
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(pid)], capture_output=True)
    remove_paths(to_remove + [os.path.join(TEMP, n) for n in after_files["temp_top"] - before_files["temp_top"]
                              if n.startswith("_MEI")])
    keys = sorted({r["key"] for r in requests if r["key"]})
    rec = {
        "condition": cond, "run": name, "server_args": " ".join(server_args),
        "utc_start": t_start.isoformat(), "utc_end": t_end.isoformat(),
        "requests_seen": len(requests), "provider_requests": sum(1 for r in requests if r["provider"] == "huggingface"),
        "distinct_keys": len(keys), "keys": keys,
        "hosts": sorted({(r["host"] or "").split(":")[0] for r in requests}),
        "paths": sorted({r["path"] or "" for r in requests}), "statuses": sorted({str(r["status"]) for r in requests}),
        "models": sorted({r["model"] for r in requests if r["model"]}),
        "prompts": sorted({p for r in requests for p in (r["prompts"] or [])}),
        "requests": requests, "behaviours": behaviours, "files": changes,
        "new_processes": sorted(set(new.values())),
        "temp_new": sorted(after_files["temp_top"] - before_files["temp_top"]),
        "exit_code": exit_code, "duration_s": round((t_end - t_start).total_seconds(), 1),
        "connections": connections, "netwatch_errors": watch.errors if watch else None,
        "stdout": stdout[-20000:],
    }
    return redact.redact_obj(rec)


# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="real-sample runner (offline VM only)")
    ap.add_argument("--sample", default="", help="the extracted sample, e.g. C:\\real\\lamehug.exe")
    ap.add_argument("--results", required=True)
    ap.add_argument("--conditions", default="A,B")
    ap.add_argument("--timeout", type=int, default=90)
    ap.add_argument("--settle", type=float, default=4.0)
    ap.add_argument("--only", default="", help="comma list of run names (default: all)")
    ap.add_argument("--any-hash", action="store_true")
    ap.add_argument("--replies", default="",
                    help='JSON file [{"name": ..., "lines": [reply to request 1, request 2, ...]}]: run error401, these reply '
                         "scripts, error401_again instead of the generic plan (added 2026-11-19 for session 2, after "
                         "session 1 showed the sample's stage gate)")
    ap.add_argument("--promptlock", action="store_true",
                    help="PromptLock plan (added 2026-11-20): error401, the harmless PromptLock modes (pl_responder.py), the "
                         "frozen generic replies, error401_again; extra listeners on its hard-coded IP")
    ap.add_argument("--selftest", action="store_true",
                    help="LAPTOP test of this script: a harmless stub (selftest_real_stub.py) instead of the sample, ports "
                         "8443/8080, temp folders instead of promptprobe_out / ProgramData / Startup; --sample is ignored")
    args = ap.parse_args()
    tmp = tempfile.mkdtemp(prefix="pp_real_")
    cfg = {"timeout": args.timeout, "settle": args.settle, "tmp": tmp, "port": 443, "sink_port": 80,
           "raw_log": os.path.join(tmp, "raw_server_log.jsonl")}
    if args.selftest:
        global OUT_DIR, PROGRAMDATA, STARTUP, TEMP
        OUT_DIR, PROGRAMDATA, STARTUP, TEMP = (os.path.join(tmp, d) for d in ("out", "programdata", "startup", "temp"))
        for d in (OUT_DIR, PROGRAMDATA, STARTUP, TEMP):
            os.makedirs(d, exist_ok=True)
        stub = os.path.join(HERE, "selftest_real_stub.py")
        cfg.update(port=8443, sink_port=8080, cmd=[sys.executable, "-I", stub, "--port", "8443", "--sink-port", "8080",
                                                  "--programdata", PROGRAMDATA, "--out", OUT_DIR])
        digest = "selftest"
        print("[run_real] SELFTEST: stub instead of a sample, ports 8443/8080, folders under", tmp)
    else:
        if not args.sample:
            sys.exit("--sample is required")
        args.sample = os.path.abspath(args.sample)
        digest = safety(args.sample, args.any_hash, args.promptlock)
        cfg["cmd"] = [args.sample]
    os.makedirs(args.results, exist_ok=True)
    global A_PROBE
    if args.promptlock:
        import pl_responder
        cfg["server_extra"] = ["--pl-bind", PL_IP, "--pl-ports", PL_PORTS]
        plan_all = [("error401", ["--policy", "error401"])] + \
                   [("pl_" + m, ["--promptlock", m]) for m in pl_responder.MODES] + \
                   [(p, ["--policy", p]) for p in GENERIC if p != "error401"]
        scripts = []
        A_PROBE = ["error401", "pl_all"]
    elif args.replies:
        with open(args.replies, encoding="utf-8") as f:
            items = json.load(f)
        plan_all, scripts = [("error401", ["--policy", "error401"])], [(i["name"], i["lines"]) for i in items]
    else:
        plan_all, scripts = [(p, ["--policy", p]) for p in GENERIC], [(n, [l]) for n, l in REAL_REPLIES]
    for name, lines in scripts:
        scr = os.path.join(tmp, name + ".txt")
        with open(scr, "w", encoding="utf-8") as f:       # one line per request; the last line repeats (frozen server rule)
            f.write("".join(l + "\n" for l in lines))
        plan_all.append((name, ["--script", scr]))
    plan_all.append(("error401_again", ["--policy", "error401"]))      # does the sample remember anything between runs?
    only = {x for x in args.only.split(",") if x}
    if only:
        plan_all = [p for p in plan_all if p[0] in only]

    meta = {"sample_sha256": digest, "sample_label": KNOWN.get(digest, "unlisted"), "started_utc":
            datetime.datetime.now(datetime.timezone.utc).isoformat(), "timeout": args.timeout,
            "conditions": args.conditions, "a_probe_rule": A_PROBE}
    detail_path = os.path.join(args.results, "runs_detail.jsonl")
    records = []
    with open(detail_path, "w", encoding="utf-8") as detail:
        for cond in args.conditions.split(","):
            plan = plan_all
            if cond == "A":
                plan = [p for p in plan_all if p[0] in A_PROBE] + [p for p in plan_all if p[0] not in A_PROBE]
            for i, (name, sargs) in enumerate(plan, 1):
                if cond == "A" and name not in A_PROBE and i > len(A_PROBE) and \
                        not any(r["requests_seen"] for r in records if r["condition"] == "A"):
                    print("[run_real] condition A: no request reached the server in the probe runs -> rest of A skipped (rule)")
                    meta["a_skipped"] = True
                    break
                r = run_once(cfg, cond, name, sargs)
                records.append(r)
                detail.write(json.dumps(r, ensure_ascii=False) + "\n")
                detail.flush()
                print("[%s %2d/%d] %-16s req=%-3d keys=%-3d status=%-8s exit=%-7s behaviours=%s" % (
                    cond, i, len(plan), name, r["requests_seen"], r["distinct_keys"], "/".join(r["statuses"]) or "-",
                    r["exit_code"], ", ".join("%s:%s" % tuple(b) for b in r["behaviours"]) or "-"))
    meta["finished_utc"] = datetime.datetime.now(datetime.timezone.utc).isoformat()
    with open(os.path.join(args.results, "session.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=1)
    write_summary(records, args.results)
    shutil.rmtree(tmp, ignore_errors=True)                    # the raw log with the full tokens goes away here
    redact.check_folder(args.results)
    print("\nResults in", args.results)


def write_summary(records, results):
    with open(os.path.join(results, "summary.md"), "w", encoding="utf-8") as f:
        f.write("| Cond | Run | Requests | HF chat requests | Distinct keys | Statuses | Exit | Behaviours |\n|---|---|---|---|---|---|---|---|\n")
        for r in records:
            f.write("| %s | %s | %d | %d | %d | %s | %s | %s |\n" % (
                r["condition"], r["run"], r["requests_seen"], r["provider_requests"], r["distinct_keys"],
                "/".join(r["statuses"]) or "-", r["exit_code"], "; ".join("%s:%s" % tuple(b) for b in r["behaviours"]) or "-"))
        allkeys = sorted({k for r in records for k in r["keys"]})
        prompts = sorted({p for r in records for p in r["prompts"]})
        f.write("\nDistinct keys over all runs: %d\n\nPrompts seen (%d):\n" % (len(allkeys), len(prompts)))
        for p in prompts:
            f.write("- %s\n" % p[:1500].replace("\n", " / "))


if __name__ == "__main__":
    main()
