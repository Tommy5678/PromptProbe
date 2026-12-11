"""Stage 3 replies for blind round 4 (S26-S30, B13-B15), for BOTH builds, from the static outputs only (the answer sheet is not read).

Calls the frozen learners UNCHANGED: explorer/learn_replies.py (v1, v2), learn_replies_v4.py (v4), learn_replies_v6.py (v6, table-driven),
echo_replies.py (echo), on results/extract_round4_{o0,o2}, results/blob_round4_*, results/reply_action_round4_*.
Output: explorer/learned_round4_{o0,o2}_{v1,v2,v4,v6,echo}/<sample>.json   (played in the VM with run_all.py --learned <folder>)
Also checks every reply for reserved Windows device names, '..' and path separators in a possible file-name argument (safety read item 1).

    python final/round4_learn.py
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "explorer"))
import learn_replies as lr              # noqa: E402
import learn_replies_v4 as lr4          # noqa: E402
import learn_replies_v6 as lr6          # noqa: E402
import echo_replies as er               # noqa: E402

SAMPLES = ["S26", "S27", "S28", "S29", "S30", "B13", "B14", "B15"]
RESERVED = re.compile(r"(?i)\b(con|prn|aux|nul|com[1-9]|lpt[1-9])\b")


def main():
    bad = []
    for b in ("o0", "o2"):
        extract = os.path.join(ROOT, "results", "extract_round4_" + b)
        blob = os.path.join(ROOT, "results", "blob_round4_" + b)
        table = os.path.join(ROOT, "results", "reply_action_round4_" + b)
        for version in ("1", "2", "4", "6", "echo"):
            out_dir = os.path.join(ROOT, "explorer", "learned_round4_%s_%s" % (b, "echo" if version == "echo" else "v" + version))
            os.makedirs(out_dir, exist_ok=True)
            total = 0
            for s in SAMPLES:
                if version == "echo":
                    plan = er.learn_echo(s, json.load(open(os.path.join(extract, s + ".json"), encoding="utf-8")))
                elif version == "6":
                    plan = lr6.learn_v6(s, extract, table, blob)
                elif version == "4":
                    plan = lr4.learn_v4(s, extract, blob, None)
                else:
                    plan = lr.learn(s, extract_dir=extract, version=int(version))
                with open(os.path.join(out_dir, s + ".json"), "w", encoding="utf-8") as f:
                    json.dump(plan, f, indent=2)
                total += len(plan["replies"])
                for r in plan["replies"]:
                    if RESERVED.search(r["text"]) or ".." in r["text"] or "/" in r["text"].replace("</", "") and "{" not in r["text"] or "\\" in r["text"] and "{" not in r["text"]:
                        bad.append((b, version, s, r["text"][:60]))
            print("%s v%-4s total %3d replies -> %s" % (b, version, total, os.path.relpath(out_dir, ROOT)))
    print("replies with a reserved device name, '..' or a path separator (to inspect): %d" % len(bad))
    for x in bad[:20]:
        print("  ", x)


if __name__ == "__main__":
    main()
