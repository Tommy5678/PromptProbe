r"""run_loop.py - the CLOSED LOOP for one sample.  INSIDE THE OFFLINE VM ONLY (or --selftest on the laptop, harmless stub).

Before (sessions 1-3 of the case studies, rounds 6-7) the loop around the analysis was run by hand: run the sample, read the
wire prompts, run a learner, start a second session with its replies.  Here it is one command:
  * the server answers EVERY request from its own prompt with final/loop_learn.py (real_server.py --loop, addition 6), so a
    prompt that appears for the first time is answered at once, inside the same run;
  * the driver then re-runs the sample, changing ONE answer at a time, until nothing is left to try:
       1. error401            the revoked-key run (what a normal sandbox sees)
       2. loop00              every prompt gets its default reply
       3. for every prompt class seen, for every other candidate: one run that changes only that answer, in the same
          context (the answers that led to that prompt the first time)
       4. a class that appears for the FIRST time in such a run adds its own variants (this is where the loop closes)
       5. stop when the queue is empty or --max-runs loop runs were made;  error401_again last
  * every run records which prompt classes were NEW in it: "a new prompt appeared on the wire after this reply", the signal
    that showed S36 passing its gate when nothing changed on the host (round 6).

--netwatch (2026-12-08): VM-wide connection logging (netwatch.py).  Every connection of the sample to an address outside the
VM's loopback is recorded; once net_helper.py (admin window) has put that address on the loopback adapter, the server gets a
listener on it (real_server.py --listen) and the run is repeated once with it.  Replaces the hand-made PromptLock address.
v2 (2026-12-09): UDP sends too (net_helper.py reads Windows' connection audit; real_server.py --listen-udp), and the run
that is repeated with a new listener is marked "net_superseded": scorers leave it out of the behaviour sets, because the
same answer recorded once without and once with the listener would otherwise look like two different behaviours.

It reuses run_real.py (safety checks, one run, watched places, clean-up, redaction).  Output has the run_real
format (runs_detail.jsonl, summary.md, session.json), so the existing scorers read it, plus loop_trace.json.

    python -I C:\promptprobe\real\final\real\run_loop.py --sample C:\real\sample.exe --results C:\promptprobe\real\results_loop
    python final\real\run_loop.py --selftest --results %TEMP%\loop_selftest          (laptop, harmless stub)
"""
import argparse
import collections
import datetime
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "final"))
import loop_learn                                        # noqa: E402
import netwatch                                          # noqa: E402
import redact                                            # noqa: E402
import run_real as R                                     # noqa: E402  (unchanged: safety, run_once, snapshots, redaction)


def loop_steps(rec):
    """[(class key, index, number of candidates, candidate name, prompts)] of the loop-answered requests of one run."""
    out = []
    for q in rec.get("requests") or []:
        step = q.get("step") or ""
        if step.startswith("loop|"):
            _, key, frac, name = step.split("|", 3)
            i, n = (int(x) for x in frac.split("/"))
            out.append((key, i, n, name, q.get("prompts") or []))
    return out


SELFTEST_EP = "127.0.0.3:2222"                           # --selftest --netwatch: the stub's "hard-coded" endpoint


def selftest_decoy():
    """Laptop selftest only: a socket that accepts connections into its backlog but never answers, so the stub's connection
    shows up in the TCP table (in the VM the default route on the loopback adapter does this for any address)."""
    import socket
    s = socket.socket()
    ip, port = SELFTEST_EP.split(":")
    s.bind((ip, int(port)))
    s.listen(8)
    return s


def udp_sightings(rec, sample_path, log_path=None):
    """v2: UDP sends of THIS run's sample, from net_helper.py's "udp_seen" lines (Windows' audit, read by the admin helper):
    same program file name, event time inside the run.  Connection dicts like netwatch.Watcher.connections()."""
    log_path = log_path or os.path.join(netwatch.HELPER_DIR, "helper_log.jsonl")
    exe = os.path.basename(sample_path).lower()
    t0, t1 = rec["utc_start"][:19], rec["utc_end"][:19]
    out, seen = [], set()
    try:
        lines = open(log_path, encoding="utf-8").read().splitlines()
    except OSError:
        return out
    for line in lines:
        try:
            e = json.loads(line)
        except ValueError:
            continue
        if e.get("event") != "udp_seen" or os.path.basename(e.get("image", "")).lower() != exe:
            continue
        if not (t0 <= (e.get("event_utc") or "")[:19] <= t1) or e["remote"] in seen:
            continue
        seen.add(e["remote"])
        ip, port = e["remote"].rsplit(":", 1)
        out.append({"remote": e["remote"], "ip": ip, "port": int(port), "pid": e.get("pid"), "proto": "udp",
                    "process": exe, "first_s": None, "states": ["UDP_SENT"]})
    return out


def net_ready():
    """--netwatch in the VM: refuse unless setup_net_vm.bat (default route on the loopback adapter) and net_helper.py (fresh
    heartbeat file) are in place; otherwise the session would learn nothing."""
    import socket
    import time
    s = socket.socket()
    s.settimeout(1.5)
    try:
        s.connect((netwatch.TEST_ADDR, 9))
        sys.exit("REFUSING: a connection to %s worked?!  Check the VM network." % netwatch.TEST_ADDR)
    except socket.timeout:
        pass                                              # expected: the packet waits on the loopback adapter
    except OSError as e:
        sys.exit("REFUSING (--netwatch): %s fails at once (%s): no default route on the loopback adapter. "
                 "Run final\\real\\setup_net_vm.bat as Administrator first." % (netwatch.TEST_ADDR, e))
    finally:
        s.close()
    try:
        age = time.time() - os.path.getmtime(netwatch.HELPER_ALIVE)
    except OSError:
        age = None
    if age is None or age > 30:
        sys.exit("REFUSING (--netwatch): net_helper.py is not running (no fresh %s). Start it in an ADMINISTRATOR window."
                 % netwatch.HELPER_ALIVE)
    print("[run_loop] netwatch ready: default route on the loopback adapter, net_helper.py alive")


def main():
    ap = argparse.ArgumentParser(description="closed-loop runner (offline VM only)")
    ap.add_argument("--sample", default="")
    ap.add_argument("--results", required=True)
    ap.add_argument("--condition", default="B", choices=("A", "B"),
                    help="B (default) = CA bundle variables set, as in the case studies; A = the sample's own trust store")
    ap.add_argument("--timeout", type=int, default=60)
    ap.add_argument("--settle", type=float, default=4.0)
    ap.add_argument("--max-runs", type=int, default=40, help="at most this many loop runs (error401 runs not counted)")
    ap.add_argument("--any-hash", action="store_true")
    ap.add_argument("--promptlock-net", action="store_true",
                    help="listeners on PromptLock's hard-coded IP (loopback adapter, setup_pl_vm.bat), as run_real --promptlock")
    ap.add_argument("--netwatch", action="store_true",
                    help="VM-wide connection logging: learn hard-coded addresses (needs setup_net_vm.bat + net_helper.py)")
    ap.add_argument("--selftest", action="store_true", help="LAPTOP: harmless stub selftest_loop_stub.py instead of a sample")
    args = ap.parse_args()

    tmp = tempfile.mkdtemp(prefix="pp_loop_")
    cfg = {"timeout": args.timeout, "settle": args.settle, "tmp": tmp, "port": 443, "sink_port": 80,
           "raw_log": os.path.join(tmp, "raw_server_log.jsonl")}
    if args.selftest:
        R.OUT_DIR, R.PROGRAMDATA, R.STARTUP, R.TEMP = (os.path.join(tmp, d) for d in ("out", "programdata", "startup", "temp"))
        for d in (R.OUT_DIR, R.PROGRAMDATA, R.STARTUP, R.TEMP):
            os.makedirs(d, exist_ok=True)
        stub = "selftest_net_stub.py" if args.netwatch else "selftest_loop_stub.py"
        cfg.update(port=8443, sink_port=8080, timeout=min(args.timeout, 20), settle=min(args.settle, 1.0),
                   cmd=[sys.executable, "-I", os.path.join(HERE, stub), "--port", "8443", "--out", R.OUT_DIR])
        if args.netwatch:                                 # the stub's "hard-coded address" is 127.0.0.3 (laptop: no helper)
            netwatch.EXTRA_CANDIDATES.add(SELFTEST_EP.split(":")[0])
        digest = "selftest"
        print("[run_loop] SELFTEST: stub instead of a sample, ports 8443/8080, folders under", tmp)
    else:
        if not args.sample:
            sys.exit("--sample is required")
        args.sample = os.path.abspath(args.sample)
        digest = R.safety(args.sample, args.any_hash, args.promptlock_net)
        cfg["cmd"] = [args.sample]
        if args.netwatch:
            net_ready()
    base_extra = ["--pl-bind", R.PL_IP, "--pl-ports", R.PL_PORTS] if args.promptlock_net else []
    cfg["server_extra"] = list(base_extra)
    cfg["netwatch"] = args.netwatch
    learned, unredirected = [], set()                    # endpoints "ip:port" with a listener / seen but not on the VM
    learned_udp = []                                     # v2: UDP endpoints "ip:port" with a UDP listener
    os.makedirs(args.results, exist_ok=True)

    records, trace, classes = [], {"runs": [], "classes": {}}, {}
    detail = open(os.path.join(args.results, "runs_detail.jsonl"), "w", encoding="utf-8")

    def run(name, server_args, overrides=None):
        cfg["server_extra"] = base_extra + (["--listen", ",".join(learned)] if learned else []) +             (["--listen-udp", ",".join(learned_udp)] if learned_udp else [])
        cfg["net_listening"] = list(learned)
        decoy = selftest_decoy() if args.selftest and args.netwatch and SELFTEST_EP not in learned else None
        try:
            r = R.run_once(cfg, args.condition, name, server_args)
        finally:
            if decoy:
                decoy.close()
        r["loop_overrides"] = overrides
        r["net_listening"] = list(learned)
        new_eps = []
        for c in r.get("connections") or []:
            ep = c["remote"]
            if ep in learned or ep in new_eps:
                continue
            if netwatch.is_local(c["ip"]):                # net_helper.py has put the address on the loopback adapter
                new_eps.append(ep)
            elif ep not in unredirected:
                unredirected.add(ep)
                print("[run_loop] WARNING: %s was not put on the VM (is net_helper.py running?)" % ep)
        learned.extend(new_eps)
        if args.netwatch and not args.selftest:          # v2: UDP sends, from net_helper.py's reading of Windows' audit
            for c in udp_sightings(r, cfg["cmd"][0]):
                r.setdefault("connections", []).append(c)
                ep = c["remote"]
                if ep in learned_udp or ep + "/udp" in new_eps:
                    continue
                r["behaviours"].append(("connect", ep + "/udp"))    # a send nobody received (with a listener: network)
                if netwatch.is_local(c["ip"]):
                    new_eps.append(ep + "/udp")
                    learned_udp.append(ep)
                elif ep + "/udp" not in unredirected:
                    unredirected.add(ep + "/udp")
                    print("[run_loop] WARNING: %s/udp was not put on the VM (is net_helper.py running?)" % ep)
        r["net_new_endpoints"] = new_eps
        r["net_listening_udp"] = [e for e in learned_udp if e + "/udp" not in new_eps]
        records.append(r)
        return r

    def save(r):
        detail.write(json.dumps(r, ensure_ascii=False) + "\n")
        detail.flush()
        print("[loop %-14s] req=%-3d new classes=%-2d exit=%-7s behaviours=%s%s" % (
            r["run"], r["requests_seen"], len(r.get("loop_new_classes") or []), r["exit_code"],
            ", ".join("%s:%s" % tuple(b) for b in r["behaviours"]) or "-",
            ("  NEW ENDPOINTS: " + ", ".join(r["net_new_endpoints"])) if r.get("net_new_endpoints") else ""))

    save(run("error401", ["--policy", "error401"]))
    queue, tried, k = collections.deque([{}]), set(), 0
    while queue and k < args.max_runs:
        ov = queue.popleft()
        sig = json.dumps(ov, sort_keys=True)
        if sig in tried:
            continue
        tried.add(sig)
        plan = os.path.join(tmp, "plan_%02d.json" % k)
        with open(plan, "w", encoding="utf-8") as f:
            json.dump({"overrides": ov}, f)
        name = "loop%02d" % k
        r = run(name, ["--loop", plan], ov)
        k += 1
        new, used = [], {}
        for key, i, n, cname, prompts in loop_steps(r):
            used.setdefault(key, cname)
            if key in classes:
                continue
            a = loop_learn.analyse(prompts)
            classes[key] = {"label": a["label"], "candidates": n, "first_run": name, "context": dict(ov),
                            "tags": ["%s:%s" % t for t in a["tags"]], "words": a["words"],
                            "contract": a["folders"] + a["files"], "lang": a["lang"]}
            new.append(key)
            for j in range(1, n):                             # its variants, in the context where it appeared
                queue.append(dict(ov, **{key: j}))
        r["loop_new_classes"] = new
        r["loop_answers"] = used
        if r["net_new_endpoints"]:                        # a listener now exists: the same answers once more, with it
            tried.discard(sig)
            queue.appendleft(ov)
            r["net_superseded"] = True                    # v2: this run is repeated with the listener; flags use the repeat
        trace["runs"].append({"run": name, "overrides": ov, "answers": used, "new_classes": new,
                              "behaviours": r["behaviours"], "net_new_endpoints": r["net_new_endpoints"]})
        save(r)
    trace["stopped"] = "queue empty" if not queue else "max-runs reached (%d left in the queue)" % len(queue)
    save(run("error401_again", ["--policy", "error401"]))
    detail.close()

    trace["classes"] = classes
    trace["net_learned"], trace["net_unredirected"] = learned + [e + "/udp" for e in learned_udp], sorted(unredirected)
    with open(os.path.join(args.results, "loop_trace.json"), "w", encoding="utf-8") as f:
        json.dump(redact.redact_obj(trace), f, indent=1, ensure_ascii=False)
    meta = {"sample_sha256": digest, "sample_label": R.KNOWN.get(digest, "unlisted"), "runner": "run_loop.py",
            "condition": args.condition, "timeout": cfg["timeout"], "max_runs": args.max_runs, "loop_runs": k,
            "classes": len(classes), "stopped": trace["stopped"], "netwatch": args.netwatch,
            "net_learned": learned + [e + "/udp" for e in learned_udp], "runner_version": 2,
            "net_unredirected": sorted(unredirected),
            "finished_utc": datetime.datetime.now(datetime.timezone.utc).isoformat()}
    with open(os.path.join(args.results, "session.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=1)
    R.write_summary(records, args.results)
    sets = {tuple(sorted(map(tuple, r["behaviours"]))) for r in records if r["run"].startswith("loop")}
    print("\n%d loop runs, %d prompt classes, %d different behaviour sets; %s" % (k, len(classes), len(sets), trace["stopped"]))
    shutil.rmtree(tmp, ignore_errors=True)
    redact.check_folder(args.results)
    print("Results in", args.results)


if __name__ == "__main__":
    main()
