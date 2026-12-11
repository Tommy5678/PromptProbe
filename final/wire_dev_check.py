"""Development check of the wire-prompt adapter (final/wire_learn.py) on rounds 2-4, without a VM run.

Idea: the programs are deterministic in the reply.  Every VM run of rounds 2-4 logged which reply text(s) it sent and which
behaviours followed.  If the adapter proposes exactly a reply text that already produced a sheet behaviour in some earlier run (any
strategy, oracle included), that behaviour is reached by the adapter too.  Counting those gives a LOWER BOUND (a new reply text could
also work; that needs a VM run).  Development data: the adapter was written after rounds 2-4 were scored.

    python final/wire_dev_check.py      ->  results/final/wire_dev_check.md
"""
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import score_round3_vm as base      # noqa: E402  (covered(), NOISE)

SETS = [("round 2 (S16-S20)", "round2dev", os.path.join(ROOT, "results", "heldout_vm"), os.path.join(ROOT, "final", "blind_answers2", "answer_sheet.json"),
         ["S16", "S17", "S18", "S19", "S20"], "v4"),
        ("round 3 (S21-S25)", "round3dev", os.path.join(ROOT, "results", "round3_vm"), os.path.join(ROOT, "final", "blind_answers3", "answer_sheet.json"),
         ["S21", "S22", "S23", "S24", "S25"], "v4"),
        ("round 4 (S26-S30, -O0)", "round4dev", os.path.join(ROOT, "results", "round4_o0_vm"), os.path.join(ROOT, "final", "blind_answers4", "answer_sheet.json"),
         ["S26", "S27", "S28", "S29", "S30"], "v4")]
NOISE = set(base.NOISE) | {"storedesktopextension.exe", "softlandingtask.exe", "microsoftedgeupdate.exe"}


def norm(t):
    return (t or "").strip()


def main():
    md = ["# Wire-prompt adapter, development check on rounds 2-4 (lower bound, no VM run)", "",
          "A sheet behaviour counts as reached when the adapter proposes exactly a reply text that produced it in an earlier VM run of that "
          "round (any strategy). Same unit as the round scorers. Development data: the adapter was written after these rounds were scored.", "",
          "| Set | sheet behaviours | IDA-based v4 (VM, scored) | wire v2 (lower bound) | wire v4 (lower bound) | replies wire v2 / v4 |", "|---|---|---|---|---|---|"]
    for label, tag, base_dir, sheet_path, imit, _ in SETS:
        sheet = json.load(open(sheet_path, encoding="utf-8"))
        trig = defaultdict(set)                 # (sample, behaviour) -> set of reply tuples that produced it
        ida_v4 = defaultdict(set)
        for folder in sorted(os.listdir(base_dir)):
            p = os.path.join(base_dir, folder, "runs_detail.jsonl")
            if not os.path.exists(p):
                continue
            for line in open(p, encoding="utf-8"):
                if not line.strip():
                    continue
                r = json.loads(line)
                s = r["sample"]
                if s not in imit or r["run"] == "error401":
                    continue
                beh = {(t, n) for t, n in r["behaviours"] if not (t == "process" and n in NOISE)}
                exp = [tuple(b) for b in sheet[s]["behaviours"]]
                hit = base.covered(exp, beh)
                reps = tuple(norm(x) for x in (r.get("replies") or []) if x is not None)
                for h in hit:
                    if reps:
                        trig[(s, h)].add(reps)
                    if folder == "results_v4":
                        ida_v4[s].add(h)
        total = sum(len(sheet[s]["behaviours"]) for s in imit)
        cells = []
        nrep = []
        for v in ("v2", "v4"):
            got = 0
            n = 0
            for s in imit:
                p = os.path.join(ROOT, "explorer", "learned_%s_wire_%s" % (tag, v), s + ".json")
                texts = set()
                if os.path.exists(p):
                    texts = {norm(x["text"]) for x in json.load(open(p, encoding="utf-8"))["replies"]}
                n += len(texts)
                for b in sheet[s]["behaviours"]:
                    h = "%s:%s" % tuple(b)
                    if any(all(x in texts for x in reps) for reps in trig.get((s, h), ())):
                        got += 1
            cells.append(got)
            nrep.append(n)
        md.append("| %s | %d | %d | >= %d | >= %d | %d / %d |" % (label, total, sum(len(v) for v in ida_v4.values()), cells[0], cells[1], nrep[0], nrep[1]))
    md += ["", "Read: the adapter only sees what the program writes in its first request, never its string comparisons, so it reaches "
           "the behaviours whose trigger words are listed in the prompt. Behaviours that need a JSON field name, a menu number or a "
           "second request (round 4's S26-S28) are left to the local model (v3), which also reads only the wire."]
    out = os.path.join(ROOT, "results", "final", "wire_dev_check.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
