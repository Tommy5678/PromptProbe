"""
score.py - scores the extraction methods against samples/ground_truth.json.

Methods (each one is a folder of <sample>.json files with a "summary" block):
  baseline_strings   results/baseline/      (strings + regex, no data flow)
  promptprobe        results/extract/       (IDA extractor, data flow + decoding)
Missing folders are skipped, so this works before the IDA results exist.

Per sample and field it counts:
  TP  correct items reported,  FN  true items missed,  FP  wrong items reported
Fields:
  keys_sent  exact match. A decoy key reported as "sent" is a FP (also counted
             separately as decoy_fp).
  hosts      exact match.
  endpoints  a true endpoint counts as found if its host AND its path were
             reported (format placeholders like %s in a reported path match any
             model name, e.g. /v1beta/models/%s:generateContent).
  models     exact match.
  prompts    match after whitespace / \\" normalisation; a reported prompt that
             matches no true prompt is a FP.
A sample "works" for a method if keys_sent, endpoints and models are all
correct: no misses, and no false positives in keys (no decoys!) and models.
Prompts are reported separately (plan, Step 4.5).

Outputs: results/extract_scores.csv, results/extract_scores.md
Usage:   python eval/score.py
"""
import csv
import json
import os
import re
from urllib.parse import urlsplit

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
GT_PATH = os.path.join(ROOT, "samples", "ground_truth.json")
METHODS = [("baseline_strings", os.path.join(ROOT, "results", "baseline")),
           ("promptprobe", os.path.join(ROOT, "results", "extract"))]
FIELDS = ["keys_sent", "hosts", "endpoints", "models", "prompts"]


def norm_prompt(s):
    return " ".join(s.replace('\\"', '"').split())


def prompt_match(a, b):
    a, b = norm_prompt(a), norm_prompt(b)
    if a == b:
        return True
    short, long_ = (a, b) if len(a) < len(b) else (b, a)
    return len(short) >= 30 and short in long_ and len(short) >= 0.8 * len(long_)


def path_matches(reported, true_path):
    rx = re.escape(reported)
    rx = re.sub(r"%l?[sS]|%S", "[^/:?]+", rx.replace("\\%", "%"))
    return re.fullmatch(rx, true_path) is not None


def score_sample(gt, summ):
    """Returns {field: (tp, fn, fp)} plus extras."""
    res = {}
    rep_keys = set(summ.get("keys_sent", []))
    true_keys = set(gt["keys_sent"])
    res["keys_sent"] = (len(rep_keys & true_keys), len(true_keys - rep_keys), len(rep_keys - true_keys))
    decoy_fp = len(rep_keys & set(gt.get("decoy_keys", [])))

    rep_hosts = set(summ.get("hosts", []))
    true_hosts = set(gt["hosts"])
    res["hosts"] = (len(rep_hosts & true_hosts), len(true_hosts - rep_hosts), len(rep_hosts - true_hosts))

    rep_paths = summ.get("paths", [])
    tp = 0
    for ep in gt["endpoints"]:
        u = urlsplit(ep)
        if u.hostname in rep_hosts and any(path_matches(p, u.path) for p in rep_paths):
            tp += 1
    res["endpoints"] = (tp, len(gt["endpoints"]) - tp, len(rep_hosts - true_hosts))

    rep_models = set(summ.get("models", []))
    true_models = set(gt["models"])
    res["models"] = (len(rep_models & true_models), len(true_models - rep_models), len(rep_models - true_models))

    rep_prompts = summ.get("prompts", [])
    tp = sum(any(prompt_match(t, r) for r in rep_prompts) for t in gt["prompts"])
    fp = sum(not any(prompt_match(t, r) for t in gt["prompts"]) for r in rep_prompts)
    res["prompts"] = (tp, len(gt["prompts"]) - tp, fp)

    works = (res["keys_sent"][1] == 0 and res["keys_sent"][2] == 0 and res["endpoints"][1] == 0
             and res["models"][1] == 0 and res["models"][2] == 0)
    decoys_flagged = len(set(summ.get("decoys", [])) & set(gt.get("decoy_keys", [])))
    return res, works, decoy_fp, decoys_flagged


def sample_key(s):
    return int(s[1:]) if s[1:].isdigit() else 999


def main():
    with open(GT_PATH, encoding="utf-8") as f:
        gt_all = {k: v for k, v in json.load(f).items() if not k.startswith("_")}
    # core = S1-S6 (written with the tool); limits = S7-S10 (written after the
    # tool was frozen).  Scored and reported separately.
    groups = [("core", sorted([s for s in gt_all if not gt_all[s].get("limits_sample")], key=sample_key)),
              ("limits", sorted([s for s in gt_all if gt_all[s].get("limits_sample")], key=sample_key))]
    rows, md = [], []
    totals = {}
    for group, samples in groups:
        if not samples:
            continue
        md.append("## %s samples (%s)\n" % (group, ", ".join(samples)))
        for method, folder in METHODS:
            if not os.path.isdir(folder):
                print("skip %s (no %s)" % (method, os.path.relpath(folder, ROOT)))
                continue
            md.append("### %s\n" % method)
            md.append("| Sample | keys sent (TP/FN/FP) | decoys reported as sent | hosts | endpoints | models | prompts | works? |")
            md.append("|---|---|---|---|---|---|---|---|")
            n_works, n_samples = 0, 0
            for sample in samples:
                p = os.path.join(folder, sample + ".json")
                n_samples += 1
                if not os.path.exists(p):
                    md.append("| %s | (no output) | | | | | | no |" % sample)
                    continue
                with open(p, encoding="utf-8") as f:
                    summ = json.load(f)["summary"]
                res, works, decoy_fp, decoys_flagged = score_sample(gt_all[sample], summ)
                n_works += works
                for field in FIELDS:
                    tp, fn, fp = res[field]
                    rows.append({"group": group, "method": method, "sample": sample, "field": field,
                                 "tp": tp, "fn": fn, "fp": fp})
                    t = totals.setdefault((group, method, field), [0, 0, 0])
                    t[0] += tp; t[1] += fn; t[2] += fp
                cell = lambda f: "%d/%d/%d" % res[f]
                md.append("| %s | %s | %d | %s | %s | %s | %s | %s |" % (
                    sample, cell("keys_sent"), decoy_fp, cell("hosts"), cell("endpoints"),
                    cell("models"), cell("prompts"), "**yes**" if works else "no"))
            md.append("\n**%s (%s): works on %d of %d samples.**\n" % (method, group, n_works, n_samples))
            rows.append({"group": group, "method": method, "sample": "ALL", "field": "works",
                         "tp": n_works, "fn": n_samples - n_works, "fp": ""})

    if not rows:
        print("nothing to score")
        return
    md.append("## Totals (precision / recall per field)\n")
    md.append("| Group | Method | Field | TP | FN | FP | Precision | Recall |")
    md.append("|---|---|---|---|---|---|---|---|")
    for (group, method, field), (tp, fn, fp) in sorted(totals.items()):
        prec = tp / float(tp + fp) if tp + fp else 0.0
        rec = tp / float(tp + fn) if tp + fn else 0.0
        md.append("| %s | %s | %s | %d | %d | %d | %.2f | %.2f |" % (group, method, field, tp, fn, fp, prec, rec))

    with open(os.path.join(ROOT, "results", "extract_scores.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["group", "method", "sample", "field", "tp", "fn", "fp"])
        w.writeheader()
        w.writerows(rows)
    with open(os.path.join(ROOT, "results", "extract_scores.md"), "w", encoding="utf-8") as f:
        f.write("# Extraction scores vs ground truth\n\nCells are TP/FN/FP.\n\n" + "\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
