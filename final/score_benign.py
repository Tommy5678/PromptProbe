"""Score the Stage 1 extractor on the BENIGN control set B1-B8 (same scoring rules as eval/score.py, read-only import).

Reads  samples/benign/ground_truth.json  and  results/extract_benign/B*.json  (lab server, frozen extractor),
writes results/final/benign_extract_scores.md.  Same layout as final/score_blind.py.

    python final/score_benign.py
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "eval"))
import score as sc          # noqa: E402  (read-only use of the frozen scorer)

ANSWERS = os.path.join(ROOT, "samples", "benign", "ground_truth.json")
FOLDER = os.path.join(ROOT, "results", "extract_benign")


def main():
    with open(ANSWERS, encoding="utf-8") as f:
        gt_all = json.load(f)
    samples = sorted((s for s in gt_all if not s.startswith("_")), key=sc.sample_key)
    md = ["# Stage 1 extractor on the benign control set B1-B8", "",
          "Cells are TP/FN/FP (same rules as eval/score.py). Ground truth: `samples/benign/ground_truth.json`.", "",
          "| Sample | keys sent | hosts | endpoints | models | prompts | works? |", "|---|---|---|---|---|---|---|"]
    detail = []
    totals = dict((f, [0, 0, 0]) for f in sc.FIELDS)
    n_works = 0
    for s in samples:
        with open(os.path.join(FOLDER, s + ".json"), encoding="utf-8") as f:
            data = json.load(f)
        summ = data["summary"]
        res, works, decoy_fp, _ = sc.score_sample(gt_all[s], summ)
        n_works += works
        for fld in sc.FIELDS:
            for i in range(3):
                totals[fld][i] += res[fld][i]
        md.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            s, *["%d/%d/%d" % res[fld] for fld in sc.FIELDS], "**yes**" if works else "no"))
        rep = summ.get("prompts", [])
        miss = [t for t in gt_all[s]["prompts"] if not any(sc.prompt_match(t, r) for r in rep)]
        extra = [r for r in rep if not any(sc.prompt_match(t, r) for t in gt_all[s]["prompts"])]
        detail.append("**%s**  reported keys=%s  hosts=%s  models=%s  reply_checks=%d" % (
            s, summ.get("keys_sent"), summ.get("hosts"), summ.get("models"), len(data.get("reply_checks", []))))
        if miss:
            detail.append("  - prompts missed: %s" % [m[:70] for m in miss])
        if extra:
            detail.append("  - prompts reported that are not in the ground truth: %s" % [e[:70] for e in extra])
    md += ["", "**Works (keys, endpoints, models all right): %d of %d programs.**" % (n_works, len(samples)), "",
           "| Field | TP | FN | FP | Recall |", "|---|---|---|---|---|"]
    for fld in sc.FIELDS:
        tp, fn, fp = totals[fld]
        md.append("| %s | %d | %d | %d | %.2f |" % (fld, tp, fn, fp, tp / float(tp + fn) if tp + fn else 0))
    md += ["", "## What was reported, per program", ""] + detail
    out = os.path.join(ROOT, "results", "final", "benign_extract_scores.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
