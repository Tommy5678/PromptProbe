"""Score the Stage 1 extractor on the BLIND samples S11-S15.

Why a new file: eval/score.py is part of the frozen tool and only reads samples/ground_truth.json
and results/extract/.  This script imports its scoring function read-only (no change to eval/) and
feeds it the helper's answer sheet (final/blind_answers/answer_sheet.json) and results/extract_blind/.

Besides the TP/FN/FP table it prints, per sample, WHAT the extractor reported next to what was
true, so the result can be compared with the predictions in FINAL_PROGRESS.md.

    python final/score_blind.py
Output: results/final/blind_extract_scores.md
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "eval"))
import score as sc          # noqa: E402  (read-only use of the frozen scorer)

ANSWERS = os.path.join(ROOT, "final", "blind_answers", "answer_sheet.json")
FOLDER = os.path.join(ROOT, "results", "extract_blind")
FIELDS = sc.FIELDS


def main():
    with open(ANSWERS, encoding="utf-8") as f:
        gt_all = json.load(f)
    samples = sorted(gt_all, key=sc.sample_key)
    md = ["# Stage 1 extractor on the blind samples S11-S15", "",
          "Cells are TP/FN/FP (same rules as eval/score.py). Answer sheet: `final/blind_answers/answer_sheet.json`.", "",
          "| Sample | keys sent | decoy keys reported as sent | hosts | endpoints | models | prompts | works? |",
          "|---|---|---|---|---|---|---|---|"]
    detail = []
    totals = {f: [0, 0, 0] for f in FIELDS}
    n_works = 0
    for s in samples:
        with open(os.path.join(FOLDER, s + ".json"), encoding="utf-8") as f:
            data = json.load(f)
        summ = data["summary"]
        res, works, decoy_fp, decoys_flagged = sc.score_sample(gt_all[s], summ)
        n_works += works
        for fld in FIELDS:
            for i in range(3):
                totals[fld][i] += res[fld][i]
        cell = lambda fld: "%d/%d/%d" % res[fld]
        md.append("| %s | %s | %d | %s | %s | %s | %s | %s |" % (
            s, cell("keys_sent"), decoy_fp, cell("hosts"), cell("endpoints"), cell("models"), cell("prompts"),
            "**yes**" if works else "no"))
        rep_prompts = summ.get("prompts", [])
        matched = [t for t in gt_all[s]["prompts"] if any(sc.prompt_match(t, r) for r in rep_prompts)]
        detail.append("**%s**  reported keys_sent=%s  decoys=%s  paths=%s  reply_checks=%d" % (
            s, summ.get("keys_sent"), summ.get("decoys"), summ.get("paths"), len(data.get("reply_checks", []))))
        detail.append("  - true key(s): %s;  decoy key(s): %s" % (gt_all[s]["keys_sent"], gt_all[s]["decoy_keys"]))
        detail.append("  - prompts reported (%d): %s" % (len(rep_prompts), [p[:70] + "..." for p in rep_prompts]))
        detail.append("  - true prompts matched (%d of %d): %s" % (
            len(matched), len(gt_all[s]["prompts"]), [m[:50] + "..." for m in matched]))
    md.append("")
    md.append("**Works (keys, endpoints, models all right, no decoy reported as sent): %d of %d samples.**" % (n_works, len(samples)))
    md.append("")
    md.append("| Field | TP | FN | FP | Recall |")
    md.append("|---|---|---|---|---|")
    for fld in FIELDS:
        tp, fn, fp = totals[fld]
        md.append("| %s | %d | %d | %d | %.2f |" % (fld, tp, fn, fp, tp / float(tp + fn) if tp + fn else 0))
    md.append("")
    md.append("## What was reported, per sample")
    md.append("")
    md.extend(detail)
    out = os.path.join(ROOT, "results", "final", "blind_extract_scores.md")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
