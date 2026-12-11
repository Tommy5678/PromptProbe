"""Stage 3 replies (v1, v2, v4) for the BENIGN control set B1-B8.

Calls the frozen learners unchanged (explorer/learn_replies.py for v1 and v2, explorer/learn_replies_v4.py for v4) on the
extractor output of the benign programs (results/extract_benign/).  Nothing from the ground truth is used.

Output:  explorer/learned_benign_v1|v2|v4/B*.json   (played in the VM with  run_all.py --learned <folder>)

    python final/benign_learn.py
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "explorer"))
import learn_replies as lr              # noqa: E402  (read-only use of the frozen learners)
import learn_replies_v4 as lr4          # noqa: E402

EXTRACT = os.path.join(ROOT, "results", "extract_benign")
SAMPLES = ["B%d" % i for i in range(1, 9)]


def main():
    for version in (1, 2, 4):
        out_dir = os.path.join(ROOT, "explorer", "learned_benign_v%d" % version)
        os.makedirs(out_dir, exist_ok=True)
        print("--- v%d ---" % version)
        total = 0
        for s in SAMPLES:
            plan = lr4.learn_v4(s, EXTRACT, None, None) if version == 4 else lr.learn(s, extract_dir=EXTRACT, version=version)
            with open(os.path.join(out_dir, s + ".json"), "w", encoding="utf-8") as f:
                json.dump(plan, f, indent=2)
            total += len(plan["replies"])
            print("%-3s -> %2d replies: %s" % (s, len(plan["replies"]), [r["text"][:24] for r in plan["replies"]][:8]))
        print("total %d replies (+1 error401 per sample) -> %s" % (total, os.path.relpath(out_dir, ROOT)))


if __name__ == "__main__":
    main()
