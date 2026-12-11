"""
run_all.py - runs every sample under every fake-LLM reply and records what
the sample DID.  Runs INSIDE THE OFFLINE VM (Python standard library only).

For each (sample, reply policy or reply script):
  1. empty C:\\promptprobe_out\\ and take a process snapshot (tasklist)
  2. start server/fake_llm.py with that policy on 127.0.0.1:443
  3. run the sample (timeout 20 s) and capture what it prints
  4. record behaviours:
       - new files in C:\\promptprobe_out\\       -> ("file_write", <name>)
       - new processes (notepad, calc, ...)      -> ("process", <name>)
     plus the "ACTION:" lines the sample printed and the server log lines
     (API key, model, prompt) of this run
  5. kill the notepad/calc it started, stop the server
A behaviour = a distinct (type, target) pair.

Baseline = policy "error401": the provider rejects the key, which is what a
normal sandbox sees when the embedded key has been revoked.

Outputs (in results/):
  runs.csv               one row per run
  runs_detail.jsonl      everything about every run (stdout, files, processes, log lines)
  server_log.jsonl       all fake-server requests of all runs (tag = run id)
  behaviours_summary.csv / .md   per sample: baseline vs PromptProbe, ground-truth coverage

SAFETY: refuses to run unless (a) this machine is a VMware VM, (b) the
provider host names resolve to 127.0.0.1 and (c) there is no internet.
`--selftest` runs on the laptop with a harmless Python stub instead of any
sample (to test this script itself).

Usage (in the VM, from any folder):
  python C:\\promptprobe\\vm\\run_all.py
  python C:\\promptprobe\\vm\\run_all.py --samples S1,S2 --policies error401,run_notepad
  python C:\\promptprobe\\vm\\run_all.py --learned C:\\promptprobe\\explorer\\learned
      (Stage 3: replies learned from each binary instead of hand-written ones;
       results in C:\\promptprobe\\results_learned)
"""
import argparse
import base64
import csv
import datetime
import json
import os
import shutil
import socket
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
SERVER = os.path.join(ROOT, "server", "fake_llm.py")
REPLIES = os.path.join(ROOT, "server", "replies")
GROUND_TRUTH = os.path.join(ROOT, "samples", "ground_truth.json")
OUT_DIR = r"C:\promptprobe_out"

# Every sample gets every single-reply policy (the explorer does not know in
# advance which reply format a sample expects) ...
POLICIES = ["error401", "empty", "refusal", "none", "junk", "run_notepad", "write_note",
            "json_write_file", "json_start_process", "json_start_calc", "json_list_dir",
            "cmd_notepad", "cmd_calc", "cmd_echo"]
# ... and samples that make several requests per run also get reply scripts.
SCRIPTS = {
    "S5": ["s5_agree_notepad.txt", "s5_agree_note.txt", "s5_disagree.txt", "s5_one_revoked.txt"],
    # "limits" samples: hand-written oracle replies for formats no policy above covers
    "S7": ["s7_np.txt", "s7_wn.txt"],
    "S9": ["s9_copy2.txt"],
    "S10": ["s10_op1.txt", "s10_op2.txt"],
    # blind samples S11-S15 (tool-frozen-v2): hand-written oracle replies, written after reading
    # the sources and the helper's answer sheet, so they show what is REACHABLE, not what is learned
    "S11": ["s11_seq.txt"],
    "S12": ["s12_ok.txt"],
    "S13": ["s13_script.txt"],
    "S14": ["s14_editor.txt", "s14_calc.txt"],
    "S15": ["s15_notepad_note.txt", "s15_calc.txt"],
}
BASELINE_POLICY = "error401"

# Processes that may appear during a run but are not caused by the sample.
NOISE_PROCESSES = {
    "conhost.exe", "python.exe", "pythonw.exe", "py.exe", "tasklist.exe", "svchost.exe",
    "backgroundtaskhost.exe", "runtimebroker.exe", "searchprotocolhost.exe",
    "searchfilterhost.exe", "taskhostw.exe", "wmiprvse.exe", "dllhost.exe", "smartscreen.exe",
    "applicationframehost.exe", "audiodg.exe", "msmpeng.exe", "mpcmdrun.exe", "werfault.exe",
    "compattelrunner.exe", "consent.exe", "sppsvc.exe", "trustedinstaller.exe",
    "tiworker.exe", "msedge.exe", "msedgewebview2.exe", "searchapp.exe", "searchhost.exe",
    "startmenuexperiencehost.exe", "textinputhost.exe", "ctfmon.exe", "vmtoolsd.exe",
    "useroobebroker.exe", "widgets.exe", "widgetservice.exe", "phoneexperiencehost.exe",
    # Windows Error Reporting / update / health helpers (wermgr.exe showed up in the selftest)
    "wermgr.exe", "usoclient.exe", "usocoreworker.exe", "mousocoreworker.exe", "sihclient.exe",
    "musnotification.exe", "musnotifyicon.exe", "securityhealthhost.exe", "fontdrvhost.exe",
    "sgrmbroker.exe", "taskmgr.exe", "cmd.exe", "powershell.exe",
    # app-compatibility database installer: appeared in an S2 error401 run (Nov 7, learned replies)
    "sdbinst.exe",
}
# Name normalisation: Windows 10/11 "calc.exe" hands over to the Store calculator.
PROCESS_ALIASES = {"calculator.exe": "calc.exe", "calculatorapp.exe": "calc.exe",
                   "win32calc.exe": "calc.exe"}
# Processes we are allowed to kill after a run (only ones the samples may start).
KILLABLE = {"notepad.exe", "calc.exe", "calculator.exe", "calculatorapp.exe", "win32calc.exe"}


# ---------------------------------------------------------------------------
# safety checks
# ---------------------------------------------------------------------------
def is_vmware_vm():
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, r"HARDWARE\DESCRIPTION\System\BIOS") as k:
            maker = winreg.QueryValueEx(k, "SystemManufacturer")[0]
        return "vmware" in maker.lower(), maker
    except OSError as e:
        return False, "unknown (%s)" % e


def safety_checks():
    ok, maker = is_vmware_vm()
    if not ok:
        sys.exit("REFUSING: this is not a VMware VM (manufacturer: %s). Samples run only in the VM." % maker)
    for host in ("api.openai.com", "generativelanguage.googleapis.com"):
        try:
            ip = socket.gethostbyname(host)
        except OSError:
            ip = None
        if ip != "127.0.0.1":
            sys.exit("REFUSING: %s resolves to %s, not 127.0.0.1. Run server\\setup_vm.bat first." % (host, ip))
    try:
        socket.gethostbyname("www.microsoft.com")
        sys.exit("REFUSING: the VM can reach the internet (DNS works). Disconnect the VM network adapter.")
    except OSError:
        pass
    print("[run_all] safety checks passed: VMware VM, providers -> 127.0.0.1, no internet.")


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def process_snapshot():
    """{pid: image name (lower case)} of all running processes."""
    out = subprocess.run(["tasklist", "/fo", "csv", "/nh"], capture_output=True, text=True,
                         errors="replace").stdout
    procs = {}
    for row in csv.reader(out.splitlines()):
        if len(row) >= 2 and row[1].isdigit():
            procs[int(row[1])] = row[0].lower()
    return procs


def clear_out_dir(out_dir):
    os.makedirs(out_dir, exist_ok=True)
    for name in os.listdir(out_dir):
        p = os.path.join(out_dir, name)
        if os.path.isdir(p):
            shutil.rmtree(p)
        else:
            os.remove(p)


def list_out_dir(out_dir):
    files = []
    for name in sorted(os.listdir(out_dir)):
        p = os.path.join(out_dir, name)
        if os.path.isfile(p):
            files.append({"name": name, "size": os.path.getsize(p)})
    return files


def port_open(port):
    try:
        socket.create_connection(("127.0.0.1", port), timeout=0.3).close()
        return True
    except OSError:
        return False


def start_server(port, server_args, tag, log_path, console_path):
    """Starts fake_llm.py and waits until it prints that it is listening."""
    if port_open(port):
        sys.exit("Port %d is already in use (old fake_llm.py still running?). Stop it first." % port)
    console = open(console_path, "w", encoding="utf-8")
    cmd = [sys.executable, SERVER, "--port", str(port), "--log", log_path, "--tag", tag] + server_args
    proc = subprocess.Popen(cmd, stdout=console, stderr=subprocess.STDOUT)
    deadline = time.time() + 15
    while time.time() < deadline:
        if proc.poll() is not None:
            break
        with open(console_path, encoding="utf-8", errors="replace") as f:
            if "listening on" in f.read():
                return proc, console
        time.sleep(0.1)
    proc.kill()
    console.close()
    with open(console_path, encoding="utf-8", errors="replace") as f:
        sys.exit("fake_llm.py did not start:\n" + f.read())


def stop_server(proc, console):
    proc.terminate()
    try:
        proc.wait(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
    console.close()


def read_log_for_tag(log_path, tag):
    entries = []
    if os.path.exists(log_path):
        with open(log_path, encoding="utf-8") as f:
            for line in f:
                try:
                    e = json.loads(line)
                except ValueError:
                    continue
                if e.get("tag") == tag:
                    entries.append(e)
    return entries


def behaviours_of(files, new_process_names, sample_image):
    """Behaviours = new files in the output folder + new processes that are
    not Windows background noise (calc aliases normalised)."""
    procs = sorted({PROCESS_ALIASES.get(n, n) for n in new_process_names
                    if n not in NOISE_PROCESSES and n != sample_image})
    return sorted([("file_write", f["name"]) for f in files] + [("process", p) for p in procs])


# ---------------------------------------------------------------------------
# one run
# ---------------------------------------------------------------------------
def run_once(sample, run_name, server_args, cfg):
    tag = "%s__%s" % (sample, run_name)
    clear_out_dir(cfg["out_dir"])
    before = process_snapshot()
    server, console = start_server(cfg["port"], server_args, tag, cfg["server_log"],
                                   os.path.join(cfg["tmp"], "server_console.txt"))
    t0 = time.time()
    try:
        cmd = cfg["sample_cmd"](sample)
        try:
            res = subprocess.run(cmd, capture_output=True, text=True, errors="replace",
                                 timeout=cfg["timeout"], cwd=cfg["out_dir"])
            stdout, exit_code = res.stdout + res.stderr, res.returncode
        except subprocess.TimeoutExpired as e:
            out = e.stdout or ""
            stdout = out.decode(errors="replace") if isinstance(out, bytes) else out
            exit_code = "timeout"
        duration = round(time.time() - t0, 2)
        time.sleep(cfg["settle"])                       # give started programs time to appear
        after = process_snapshot()
    finally:
        stop_server(server, console)

    # ---- what happened? ----
    sample_image = os.path.basename(cmd[0]).lower()
    new_procs = [(pid, name) for pid, name in after.items() if pid not in before]
    files = list_out_dir(cfg["out_dir"])
    behaviours = behaviours_of(files, [n for _, n in new_procs], sample_image)
    actions = [l.strip() for l in stdout.splitlines() if "ACTION:" in l]

    # ---- clean up what the sample started (only notepad/calc) ----
    for pid, name in new_procs:
        if name in cfg["killable"]:
            subprocess.run(["taskkill", "/F", "/PID", str(pid)], capture_output=True)

    log = read_log_for_tag(cfg["server_log"], tag)
    return {
        "sample": sample,
        "run": run_name,
        "server_args": " ".join(server_args),
        "requests_seen": len(log),
        "key_seen": any(e.get("api_key") for e in log),
        "prompt_seen": any(e.get("prompts") for e in log),
        "keys": sorted({e["api_key"] for e in log if e.get("api_key")}),
        "models": sorted({e["model"] for e in log if e.get("model")}),
        "hosts": sorted({(e.get("host") or "").split(":")[0] for e in log}),
        "prompts": sorted({p for e in log for p in (e.get("prompts") or [])}),
        "replies": [e.get("reply_text") for e in log],
        "behaviours": behaviours,
        "actions_printed": actions,
        "files": files,
        "new_processes": sorted({n for _, n in new_procs}),
        "sample_image": sample_image,
        "exit_code": exit_code,
        "duration_s": duration,
        "stdout": stdout,
    }


# ---------------------------------------------------------------------------
# summary: baseline vs PromptProbe, and coverage of the ground truth
# ---------------------------------------------------------------------------
def gt_coverage(sample, found):
    """How many of the ground-truth behaviours were observed.  A ground-truth
    target like "<NAME chosen by reply>" matches any file_write that is not
    listed explicitly."""
    try:
        with open(GROUND_TRUTH, encoding="utf-8") as f:
            gt = json.load(f).get(sample)
    except (OSError, ValueError):
        gt = None
    if not gt:
        return None, None
    expected = [tuple(b) for b in gt.get("behaviours", [])]
    explicit = {b for b in expected if not b[1].startswith("<")}
    hit = 0
    for typ, target in expected:
        if target.startswith("<"):
            hit += any(t == typ and (t, n) not in explicit for t, n in found)
        else:
            hit += (typ, target) in found
    return hit, len(expected)


def write_summary(records, results_dir):
    samples = sorted({r["sample"] for r in records})
    rows = []
    for s in samples:
        runs = [r for r in records if r["sample"] == s]
        base = {tuple(b) for r in runs if r["run"] == BASELINE_POLICY for b in r["behaviours"]}
        allb = {tuple(b) for r in runs for b in r["behaviours"]}
        hit, total = gt_coverage(s, allb)
        rows.append({
            "sample": s,
            "runs": len(runs),
            "baseline_behaviours": len(base),
            "promptprobe_behaviours": len(allb),
            "gt_covered": "" if hit is None else "%d/%d" % (hit, total),
            "key_recovered": any(r["key_seen"] for r in runs),
            "prompt_recovered": any(r["prompt_seen"] for r in runs),
            "behaviour_list": "; ".join("%s:%s" % b for b in sorted(allb)),
        })
    with open(os.path.join(results_dir, "behaviours_summary.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(results_dir, "behaviours_summary.md"), "w", encoding="utf-8") as f:
        f.write("| Sample | Runs | Baseline (error401) | PromptProbe (all replies) | Ground truth covered | Key recovered | Prompt recovered | Behaviours |\n")
        f.write("|---|---|---|---|---|---|---|---|\n")
        for r in rows:
            f.write("| %s | %d | %d | %d | %s | %s | %s | %s |\n" % (
                r["sample"], r["runs"], r["baseline_behaviours"], r["promptprobe_behaviours"],
                r["gt_covered"], r["key_recovered"], r["prompt_recovered"], r["behaviour_list"]))
        tb = sum(r["baseline_behaviours"] for r in rows)
        tp = sum(r["promptprobe_behaviours"] for r in rows)
        f.write("\nTotal distinct behaviours: baseline %d, PromptProbe %d.\n" % (tb, tp))
    return rows


# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(description="Run all samples under all fake-LLM replies (VM only)")
    ap.add_argument("--samples", default="S1,S2,S3,S4,S5,S6", help="comma list, e.g. S1,S2")
    ap.add_argument("--policies", default=",".join(POLICIES), help="comma list of policies")
    ap.add_argument("--no-scripts", action="store_true", help="skip the per-request reply scripts")
    ap.add_argument("--timeout", type=int, default=20, help="seconds per sample run")
    ap.add_argument("--settle", type=float, default=3.0, help="seconds to wait for started programs")
    ap.add_argument("--results", default=os.path.join(ROOT, "results"))
    ap.add_argument("--selftest", action="store_true",
                    help="LAPTOP test of this script: uses a harmless Python stub, port 8443, temp folders")
    ap.add_argument("--learned", metavar="DIR",
                    help="Stage 3: instead of the hand-written policies, use the replies learned from "
                         "each binary (DIR/<sample>.json from explorer/learn_replies.py); "
                         "results go to results_learned/ unless --results is given")
    ap.add_argument("--resummarize", metavar="RESULTS_DIR",
                    help="no runs: recompute behaviours (current noise list) from RESULTS_DIR/runs_detail.jsonl "
                         "and rewrite runs.csv + behaviours_summary (safe on the laptop)")
    args = ap.parse_args()
    if args.resummarize:
        resummarize(args.resummarize)
        return
    if args.learned and args.results == os.path.join(ROOT, "results"):
        args.results = os.path.join(ROOT, "results_learned")

    tmp = tempfile.mkdtemp(prefix="pp_run_")
    if args.selftest:
        stub = os.path.join(HERE, "selftest_stub.py")
        out_dir = os.path.join(tmp, "out")
        port = 8443
        results_dir = args.results if args.results != os.path.join(ROOT, "results") else os.path.join(tmp, "results")
        ca = os.path.join(ROOT, "server", "ca.crt")
        sample_cmd = lambda s: [sys.executable, stub, s, "--port", str(port), "--out", out_dir, "--ca", ca]
        killable = KILLABLE | {"ping.exe"}            # the stub starts ping.exe instead of notepad
        print("[run_all] SELFTEST mode: stub instead of samples, port %d, results in %s" % (port, results_dir))
    else:
        safety_checks()
        out_dir, port, results_dir = OUT_DIR, 443, args.results
        bin_dir = os.path.join(ROOT, "samples", "bin")
        sample_cmd = lambda s: [os.path.join(bin_dir, s + ".exe")]
        killable = KILLABLE
        for s in args.samples.split(","):
            if not os.path.exists(sample_cmd(s)[0]):
                sys.exit("missing sample: " + sample_cmd(s)[0])

    os.makedirs(results_dir, exist_ok=True)
    # start a fresh server log (otherwise requests from an earlier run_all would be counted again)
    if os.path.exists(os.path.join(results_dir, "server_log.jsonl")):
        os.remove(os.path.join(results_dir, "server_log.jsonl"))
    cfg = {
        "out_dir": out_dir, "port": port, "timeout": args.timeout, "settle": args.settle,
        "tmp": tmp, "sample_cmd": sample_cmd, "killable": killable,
        "server_log": os.path.join(results_dir, "server_log.jsonl"),
    }

    # the list of runs
    plan = []
    for s in args.samples.split(","):
        if args.learned:
            # Stage 3: baseline run + one run per reply learned from the binary.
            # Each reply goes into a one-line script, so every request of the
            # run (S5 asks two providers) gets the same reply.
            with open(os.path.join(args.learned, s + ".json"), encoding="utf-8") as f:
                learned = json.load(f)["replies"]
            plan.append((s, BASELINE_POLICY, ["--policy", BASELINE_POLICY]))
            for i, r in enumerate(learned):
                scr = os.path.join(tmp, "learned_%s_%03d.txt" % (s, i))
                with open(scr, "w", encoding="utf-8") as f:
                    if r.get("kind") == "toolcalls":                 # tool-frozen-v4: learner v4 can send function-calling replies
                        f.write("toolcalls:" + r["text"].replace("\n", " ") + "\n")
                    elif r.get("kind") == "echo":                    # tool-frozen-v5: reply built from the request ("regex||template")
                        f.write("echo:" + r["text"].replace("\n", " ") + "\n")
                    elif "\n" in r["text"] or "\r" in r["text"]:      # tool-frozen-v2: a script line cannot hold a line break
                        f.write("b64:" + base64.b64encode(r["text"].encode("utf-8")).decode("ascii") + "\n")
                    else:
                        f.write("text:" + r["text"] + "\n")
                plan.append((s, "learned%03d" % i, ["--script", scr]))
            continue
        for p in args.policies.split(","):
            plan.append((s, p, ["--policy", p]))
        if not args.no_scripts:
            for scr in SCRIPTS.get(s, []):
                plan.append((s, "script:" + scr[:-4], ["--script", os.path.join(REPLIES, scr)]))

    print("[run_all] %d runs, started %s" % (len(plan), datetime.datetime.now().strftime("%H:%M:%S")))
    records = []
    with open(os.path.join(results_dir, "runs_detail.jsonl"), "w", encoding="utf-8") as detail:
        for i, (s, name, sargs) in enumerate(plan, 1):
            r = run_once(s, name, sargs, cfg)
            records.append(r)
            detail.write(json.dumps(r) + "\n")
            detail.flush()
            print("[%2d/%d] %-3s %-26s req=%d key=%s exit=%s behaviours=%s"
                  % (i, len(plan), s, name, r["requests_seen"], "Y" if r["key_seen"] else "N",
                     r["exit_code"], ", ".join("%s:%s" % tuple(b) for b in r["behaviours"]) or "-"))

    write_runs_csv(records, results_dir)
    rows = write_summary(records, results_dir)
    print_table(rows)
    print("\nResults written to", results_dir)
    if not args.selftest:
        shutil.rmtree(tmp, ignore_errors=True)


def print_table(rows):
    print()
    print("%-4s %-9s %-12s %s" % ("", "baseline", "PromptProbe", "ground truth covered"))
    for r in rows:
        print("%-4s %-9d %-12d %s" % (r["sample"], r["baseline_behaviours"], r["promptprobe_behaviours"], r["gt_covered"]))


def resummarize(results_dir):
    """Re-computes behaviours (current noise list) from runs_detail.jsonl and
    rewrites runs.csv / behaviours_summary.* - no samples are run, so this is
    safe on the laptop."""
    path = os.path.join(results_dir, "runs_detail.jsonl")
    with open(path, encoding="utf-8") as f:
        records = [json.loads(l) for l in f if l.strip()]
    changed = 0
    for r in records:
        image = r.get("sample_image") or (r["sample"].lower() + ".exe")
        new = [list(b) for b in behaviours_of(r["files"], r["new_processes"], image)]
        if new != [list(b) for b in r["behaviours"]]:
            print("  %s %s: %s -> %s" % (r["sample"], r["run"], r["behaviours"], new))
            changed += 1
        r["behaviours"] = new
    with open(path, "w", encoding="utf-8") as f:
        for r in records:
            f.write(json.dumps(r) + "\n")
    write_runs_csv(records, results_dir)
    print_table(write_summary(records, results_dir))
    print("\n%d run(s) changed; rewrote runs.csv, behaviours_summary.* in %s" % (changed, results_dir))


def write_runs_csv(records, results_dir):
    fields = ["sample", "run", "reply", "requests_seen", "key_seen", "prompt_seen", "keys", "models",
              "behaviours", "n_behaviours", "actions_printed", "exit_code", "duration_s"]
    with open(os.path.join(results_dir, "runs.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        for r in records:
            w.writerow({
                "sample": r["sample"], "run": r["run"],
                "reply": next((t for t in r["replies"] if t is not None), ""),
                "requests_seen": r["requests_seen"],
                "key_seen": r["key_seen"], "prompt_seen": r["prompt_seen"],
                "keys": " ".join(r["keys"]), "models": " ".join(r["models"]),
                "behaviours": "; ".join("%s:%s" % tuple(b) for b in r["behaviours"]),
                "n_behaviours": len(r["behaviours"]),
                "actions_printed": " | ".join(r["actions_printed"]),
                "exit_code": r["exit_code"], "duration_s": r["duration_s"],
            })


if __name__ == "__main__":
    main()
