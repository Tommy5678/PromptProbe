"""Stage 3 replies for blind round 5 from the STATIC output only (answer sheet not read): frozen learners v1, v2, v4, v6, echo on the IDA
output of every round 5 file (S35 at -O0 and as S35_O2 at -O2 -s; the other programs are not native code, IDA saw nothing, so the
learners are expected to produce nothing for them, which is the point).  Plus the ORACLE replies from the sheet (written after it was opened).
Output: explorer/learned_round5_{v1,v2,v4,v6,echo}/<ID>.json, explorer/oracle_round5/<ID>.json

    python final/round5_learn.py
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

IDS = ["S31", "S32", "S33", "S34", "S35", "S35_O2", "B16", "B17"]
RESERVED = re.compile(r"(?i)\b(con|prn|aux|nul|com[1-9]|lpt[1-9])\b")


def main():
    extract = os.path.join(ROOT, "results", "extract_round5")
    blob = os.path.join(ROOT, "results", "blob_round5")
    table = os.path.join(ROOT, "results", "reply_action_round5")
    bad = []
    for version in ("1", "2", "4", "6", "echo"):
        name = "echo" if version == "echo" else "v" + version
        out_dir = os.path.join(ROOT, "explorer", "learned_round5_" + name)
        os.makedirs(out_dir, exist_ok=True)
        counts = []
        for s in IDS:
            if version == "echo":
                plan = er.learn_echo(s, json.load(open(os.path.join(extract, s + ".json"), encoding="utf-8")))
            elif version == "6":
                plan = lr6.learn_v6(s, extract, table, blob)
            elif version == "4":
                plan = lr4.learn_v4(s, extract, blob, None)
            else:
                plan = lr.learn(s, extract_dir=extract, version=int(version))
            with open(os.path.join(out_dir, s + ".json"), "w", encoding="utf-8") as f:
                json.dump(plan, f, indent=2, ensure_ascii=False)
            counts.append("%s %d" % (s, len(plan["replies"])))
            for r in plan["replies"]:
                t = r["text"]
                if RESERVED.search(t) or ".." in t or (("/" in t.replace("</", "") or "\\" in t) and "{" not in t):
                    bad.append((name, s, t[:60]))
        print("%-5s %s" % (name, ", ".join(counts)))
    sheet = json.load(open(os.path.join(ROOT, "final", "blind_answers5", "answer_sheet.json"), encoding="utf-8"))
    od = os.path.join(ROOT, "explorer", "oracle_round5")
    os.makedirs(od, exist_ok=True)
    for s in ("S31", "S32", "S33", "S34", "S35", "S35_O2"):
        sid = s.split("_")[0]
        reps = [{"text": r["reply_example"], "why": "oracle (answer sheet reply_example)", "kind": "text"}
                for r in sheet[sid]["reply_to_action"] if r.get("action")]
        with open(os.path.join(od, s + ".json"), "w", encoding="utf-8") as f:
            json.dump({"sample": s, "note": "ORACLE replies taken from the answer sheet: shows what is REACHABLE, not what is learned.",
                       "replies": reps}, f, indent=2, ensure_ascii=False)
        print("oracle", s, [r["text"][:40] for r in reps])
    print("replies with a reserved device name, '..' or a path separator (to inspect): %d" % len(bad))
    for x in bad[:20]:
        print("  ", x)


if __name__ == "__main__":
    main()
