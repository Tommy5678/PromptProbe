"""ABLATION (-O2 -s rebuild): Stage 3 replies from the O2 static outputs, plus v6 from the O2 table. Original: Stage 3 replies (v1, v2, v4 and the echo learner) for blind round 3 (S21-S25 and B9-B12).

Calls the frozen learners UNCHANGED (explorer/learn_replies.py for v1 and v2, explorer/learn_replies_v4.py for v4,
explorer/echo_replies.py for echo) on the extractor output of the round 3 programs (results/extract_round3/).
Only what the extractor found in the binaries is used; the answer sheet is NOT read.

Output:  explorer/learned_round3_v1|v2|v4|echo/<sample>.json   (played in the VM with  run_all.py --learned <folder>)

    python final/round3_learn.py
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "explorer"))
import learn_replies as lr              # noqa: E402  (read-only use of the frozen learners)
import learn_replies_v4 as lr4          # noqa: E402
import echo_replies as er               # noqa: E402
import learn_replies_v6 as lr6          # noqa: E402
TABLE = os.path.join(ROOT, "results", "reply_action_round3_o2")

EXTRACT = os.path.join(ROOT, "results", "extract_round3_o2")
SAMPLES = ["S21", "S22", "S23", "S24", "S25", "B9", "B10", "B11", "B12"]


def main():
    for version in ("1", "2", "4", "6", "echo"):
        out_dir = os.path.join(ROOT, "explorer", "learned_round3_o2_v%s" % version if version != "echo" else "learned_round3_o2_echo")
        os.makedirs(out_dir, exist_ok=True)
        print("--- %s ---" % version)
        total = 0
        for s in SAMPLES:
            if version == "echo":
                plan = er.learn_echo(s, json.load(open(os.path.join(EXTRACT, s + ".json"), encoding="utf-8")))
            elif version == "6":
                plan = lr6.learn_v6(s, EXTRACT, TABLE, os.path.join(ROOT, "results", "blob_round3_o2"))
            elif version == "4":
                plan = lr4.learn_v4(s, EXTRACT, os.path.join(ROOT, "results", "blob_round3_o2"), None)
            else:
                plan = lr.learn(s, extract_dir=EXTRACT, version=int(version))
            with open(os.path.join(out_dir, s + ".json"), "w", encoding="utf-8") as f:
                json.dump(plan, f, indent=2)
            total += len(plan["replies"])
            print("%-3s -> %2d replies: %s" % (s, len(plan["replies"]), [r["text"][:22] for r in plan["replies"]][:9]))
        print("total %d replies (+1 error401 baseline per sample) -> %s" % (total, os.path.relpath(out_dir, ROOT)))


if __name__ == "__main__":
    main()
