"""Stage 3 replies (v1 and v2) for the BLIND samples S11-S15.

Uses explorer/learn_replies.py unchanged (frozen tool): its learn() function is called with the
extractor output of the blind samples (results/extract_blind/) instead of results/extract/.
No answer-sheet information is used: only what the extractor found in the binaries.

Output:  explorer/learned_blind_v1/S*.json   explorer/learned_blind_v2/S*.json
         (same format as explorer/learned*/, played in the VM with  run_all.py --learned <folder>)

    python final/blind_learn.py
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "explorer"))
import learn_replies as lr          # noqa: E402  (read-only use of the frozen learner)

EXTRACT = os.path.join(ROOT, "results", "extract_blind")
SAMPLES = ["S11", "S12", "S13", "S14", "S15"]


def main():
    for version in (1, 2):
        out_dir = os.path.join(ROOT, "explorer", "learned_blind_v%d" % version)
        os.makedirs(out_dir, exist_ok=True)
        total = 0
        print("--- v%d ---" % version)
        for s in SAMPLES:
            plan = lr.learn(s, extract_dir=EXTRACT, version=version)
            with open(os.path.join(out_dir, s + ".json"), "w", encoding="utf-8") as f:
                json.dump(plan, f, indent=2)
            total += len(plan["replies"])
            print("%-3s %2d checks  fields=%s  values=%s  -> %d replies%s" % (
                s, plan["n_reply_checks"], plan["json_fields"], plan["values"], len(plan["replies"]),
                "  (CAPPED)" if plan["capped"] else ""))
        print("total %d replies (+1 error401 per sample) -> %s" % (total, os.path.relpath(out_dir, ROOT)))


if __name__ == "__main__":
    main()
