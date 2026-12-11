"""Score the VM session "echo" (tool v5, S17 and S20) against the predictions in FINAL_PROGRESS.md.  Laptop only.

Reads results/echo_vm/results_echo/runs_detail.jsonl and the answer sheet of the second helper (read-only; S20 is development data for
this fix, S17 is only a check that the one useless echo reply does no harm).  Writes results/final/echo_scores.md.

    python final/score_echo.py
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "final"))
import score_held_vm as sh          # noqa: E402  (read-only: noise list and the ground-truth hit rule)

RUNS = os.path.join(ROOT, "results", "echo_vm", "results_echo", "runs_detail.jsonl")
LOG = os.path.join(ROOT, "results", "echo_vm", "results_echo", "server_log.jsonl")


def main():
    with open(sh.ANSWERS, encoding="utf-8") as f:
        gt = json.load(f)
    with open(RUNS, encoding="utf-8") as f:
        runs = [json.loads(l) for l in f if l.strip()]
    with open(LOG, encoding="utf-8") as f:
        log = [json.loads(l) for l in f if l.strip()]
    removed = []
    md = ["# VM session 'echo' (tool v5): replies built from the request, S17 and S20", "",
          "| Sample | run | what the server replied (first request) | behaviours (noise removed) |", "|---|---|---|---|"]
    found = {"S17": set(), "S20": set()}
    revoked = {"S17": 0, "S20": 0}
    for r in runs:
        beh = sh.clean([tuple(b) for b in r["behaviours"]], removed)
        sent = [e["reply_text"] for e in log if e["policy"].endswith(os.path.basename(r.get("server_args", "").split("--script ")[-1])) and e.get("reply_text") is not None] \
            if r["run"].startswith("learned") else []
        shown = sent[0] if sent else ("(401)" if r["run"] == "error401" else "?")
        md.append("| %s | %s | %s | %s |" % (r["sample"], r["run"], shown, ", ".join("%s:%s" % b for b in beh) or "-"))
        if r["run"] == "error401":
            revoked[r["sample"]] += len(beh)
        else:
            found[r["sample"]] |= set(beh)
    md.append("")
    for s in ("S17", "S20"):
        hit, exp = sh.covered(gt[s], found[s])
        md.append("**%s: %d of %d ground-truth behaviours** (%s); revoked key: %d behaviours." % (s, len(hit), len(exp), ", ".join(hit) or "none", revoked[s]))
    md.append("")
    md.append("Windows noise removed (not in the frozen noise list): %s." % (", ".join(sorted(set(removed))) or "none"))
    out = os.path.join(ROOT, "results", "final", "echo_scores.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
