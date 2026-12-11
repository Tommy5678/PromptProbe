"""Compare v1, v2, v4 (and v4 + local-model answers) on the DEVELOPMENT samples, on the laptop, with referees.

S1-S10: explorer/predict_coverage.py referees; S11-S15: final/referee_blind.py.  Counts how many ground-truth behaviours
each reply set triggers.  Prediction only: the VM confirms.   python final/eval_v4_dev.py
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "explorer"))
sys.path.insert(0, os.path.join(ROOT, "final"))
import predict_coverage as pc            # noqa: E402
import referee_blind as rb               # noqa: E402

V4 = os.path.join(ROOT, "explorer", "learned_v4_dev")
V1 = [os.path.join(ROOT, "explorer", "learned"), os.path.join(ROOT, "explorer", "learned_blind_v1")]
V2 = [os.path.join(ROOT, "explorer", "learned_v2"), os.path.join(ROOT, "explorer", "learned_blind_v2")]
V3B = os.path.join(ROOT, "explorer", "learned_blind_v3")


def load_gt():
    gt = {}
    for p in (os.path.join(ROOT, "samples", "ground_truth.json"), os.path.join(ROOT, "final", "blind_answers", "answer_sheet.json")):
        with open(p, encoding="utf-8") as f:
            gt.update({k: [tuple(b) for b in v["behaviours"]] for k, v in json.load(f).items() if isinstance(v, dict) and "behaviours" in v})
    return gt


def covered(expected, found):
    explicit = {b for b in expected if not b[1].startswith("<")}
    n = 0
    for typ, tgt in expected:
        if tgt.startswith("<"):
            n += any(t == typ and (t, x) not in explicit for t, x in found)
        else:
            n += (typ, tgt) in found
    return n


def replies_from(folders, s):
    for d in folders:
        p = os.path.join(d, s + ".json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                return [(r.get("kind", "text"), r["text"]) for r in json.load(f)["replies"]]
    return []


def found_by(s, reps):
    out = set()
    for kind, text in reps:
        if int(s[1:]) <= 10:
            h = pc.REFEREE[s](text) if kind == "text" else None
            if h:
                out.add(tuple(h))
        else:
            ref = "S14fixed" if s == "S14" else s
            out |= rb.hits(ref, kind, text)
    return out


def main():
    gt = load_gt()
    rows, tot = [], {}
    for s in sorted(gt, key=lambda x: int(x[1:])):
        sets = {"v1": replies_from(V1, s), "v2": replies_from(V2, s), "v4": replies_from([V4], s)}
        if s in ("S11", "S12", "S13"):
            sets["v4+model"] = sets["v4"] + replies_from([V3B], s)
        n = len(gt[s])
        r = {k: covered(gt[s], found_by(s, v)) for k, v in sets.items()}
        for k, v in r.items():
            tot.setdefault(k, [0, 0])
            tot[k][0] += v
            tot[k][1] += n
        rows.append("| %s | %d | %s | %s | %s | %s |" % (s, n, "%d (%d replies)" % (r["v1"], len(sets["v1"])), "%d (%d)" % (r["v2"], len(sets["v2"])),
                    "%d (%d)" % (r["v4"], len(sets["v4"])), ("%d" % r["v4+model"]) if "v4+model" in r else "-"))
    md = ["# Development samples S1-S15: behaviours found (laptop referees; prediction, not VM)", "",
          "S14 is judged with the tolerant reader AS INTENDED (the real sample cannot read the model's text field, so it can never trigger anything). "
          "'v4+model' only where model answers exist (S11-S13).", "",
          "| Sample | behaviours | v1 | v2 | v4 | v4 + local model |", "|---|---|---|---|---|---|"] + rows
    md += ["", "**Totals (S1-S15):** " + ", ".join("%s %d/%d" % (k, v[0], v[1]) for k, v in tot.items() if k != "v4+model"),
           "S11-S13 with the local model: v4+model %d/%d" % tuple(tot["v4+model"])]
    out = os.path.join(ROOT, "results", "final", "v4_dev_eval.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
