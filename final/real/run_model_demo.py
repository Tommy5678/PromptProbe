r"""run_model_demo.py - MODEL-IN-THE-LOOP DEMO, step 2: serve the local model's answers to ONE stand-in.  OFFLINE VM ONLY.

Design and predictions: FINAL_PROGRESS.md, tag model-demo-predictions.  The answers were written on the laptop by
final/model_demo_generate.py (qwen2.5-coder:7b, the earlier v3 settings) from the program's own logged conversation and are
in final/model_demo/replies.json.  This runner reuses run_real.py unchanged (safety checks, one run, watched places,
clean-up, redaction):
    error401  ->  loop_model_0 .. loop_model_4 (one model answer each, frozen server --script)  ->  error401_again
with the TCP watcher on and UDP sends from net_helper.py's audit lines (run_loop.udp_sightings, as in run_loop v2).
The run names start with "loop" so that score_loop.load() treats the model runs like loop runs.
ONLY for the harmless stand-ins (they parse replies, never execute them); never for a real sample (refused below).

    python -I run_model_demo.py --program S51 --sample C:\promptprobe\real\samples\round9\bin\S51.exe --results <folder>
"""
import argparse
import datetime
import json
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
import redact                                            # noqa: E402
import run_loop                                          # noqa: E402  (udp_sightings, net_ready)
import run_real as R                                     # noqa: E402

REPLIES = os.path.join(ROOT, "final", "model_demo", "replies.json")


def main():
    ap = argparse.ArgumentParser(description="model-answer runner for the harmless stand-ins (offline VM only)")
    ap.add_argument("--program", required=True)
    ap.add_argument("--sample", required=True)
    ap.add_argument("--results", required=True)
    ap.add_argument("--condition", default="A", choices=("A", "B"))
    ap.add_argument("--timeout", type=int, default=30)
    ap.add_argument("--settle", type=float, default=4.0)
    args = ap.parse_args()
    if not os.path.basename(args.sample).upper().startswith(("S", "B")) or "\\samples\\round" not in os.path.abspath(args.sample):
        sys.exit("REFUSING: model answers are only served to the stand-ins under samples\\round*\\bin.")
    with open(REPLIES, encoding="utf-8") as f:
        replies = json.load(f).get(args.program)
    if not replies:
        sys.exit("no model answers for %s in %s" % (args.program, REPLIES))
    sample = os.path.abspath(args.sample)
    digest = R.safety(sample, True)
    run_loop.net_ready()

    tmp = tempfile.mkdtemp(prefix="pp_model_")
    cfg = {"timeout": args.timeout, "settle": args.settle, "tmp": tmp, "port": 443, "sink_port": 80, "netwatch": True,
           "raw_log": os.path.join(tmp, "raw_server_log.jsonl"), "cmd": [sample], "server_extra": []}
    os.makedirs(args.results, exist_ok=True)
    plan = [("error401", ["--policy", "error401"])]
    for rep in replies:
        scr = os.path.join(tmp, rep["name"] + ".txt")
        with open(scr, "w", encoding="utf-8") as f:
            f.write("".join(l + "\n" for l in rep["lines"]))
        plan.append(("loop_" + rep["name"], ["--script", scr]))
    plan.append(("error401_again", ["--policy", "error401"]))
    records = []
    with open(os.path.join(args.results, "runs_detail.jsonl"), "w", encoding="utf-8") as detail:
        for name, sargs in plan:
            r = R.run_once(cfg, args.condition, name, sargs)
            for c in run_loop.udp_sightings(r, sample):
                r.setdefault("connections", []).append(c)
                r["behaviours"].append(("connect", c["remote"] + "/udp"))
            records.append(r)
            detail.write(json.dumps(r, ensure_ascii=False) + "\n")
            detail.flush()
            print("[model %-14s] req=%-3d exit=%-7s behaviours=%s" % (
                name, r["requests_seen"], r["exit_code"], ", ".join("%s:%s" % tuple(b) for b in r["behaviours"]) or "-"))
    with open(os.path.join(args.results, "loop_trace.json"), "w", encoding="utf-8") as f:
        json.dump({"runs": [], "classes": {}, "stopped": "model answers served"}, f)
    meta = {"sample_sha256": digest, "program": args.program, "runner": "run_model_demo.py", "condition": args.condition,
            "timeout": args.timeout, "answers": [r["name"] for r in replies], "loop_runs": len(replies), "classes": 0,
            "stopped": "model answers served", "finished_utc": datetime.datetime.now(datetime.timezone.utc).isoformat()}
    with open(os.path.join(args.results, "session.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=1)
    R.write_summary(records, args.results)
    shutil.rmtree(tmp, ignore_errors=True)
    redact.check_folder(args.results)
    print("Results in", args.results)


if __name__ == "__main__":
    main()
