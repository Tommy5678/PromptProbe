"""Score VM session H3 (local 7B model replies on S1-S10) against ground truth AND against the laptop referees.

Reads  results/results_v3_dev/runs_detail.jsonl  (written by the frozen vm/run_all.py)
       samples/ground_truth.json                  (ground truth of S1-S10)
       explorer/learned_v3_dev/S*.json            (the replies that were sent; "why" holds how often the model said it)
Writes results/final/h3_scores.md

Three things are reported:
  1. behaviours found per sample vs the prediction written BEFORE the run (FINAL_PROGRESS.md, "Phase 4, item 1");
  2. reply by reply: did the referee (laptop prediction) agree with what the VM saw?  (tests the referees themselves);
  3. single-run view: expected number of behaviours for ONE reply drawn with the model's own frequencies
     (the honest "normal sandbox with a working key" baseline), against the revoked-key run.
Same rules as the earlier scorers: Windows background processes outside the frozen noise list are removed and listed.

    python final/score_h3.py
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "explorer"))
import predict_coverage as pc            # noqa: E402  (read-only use of the referees)

RESULTS = os.path.join(ROOT, "results", "results_v3_dev", "runs_detail.jsonl")
LEARNED = os.path.join(ROOT, "explorer", "learned_v3_dev")
EXTRA_NOISE = {"softlandingtask.exe", "microsoftedgeupdate.exe", "wmiadap.exe", "shellexperiencehost.exe", "systemsettings.exe"}
SAMPLES = ["S%d" % i for i in range(1, 11)]
# written before the run (FINAL_PROGRESS.md, commit 8255b46); do not change
PREDICTED = {"S1": 2, "S2": 3, "S3": 2, "S4": 2, "S5": 2, "S6": 0, "S7": 2, "S8": 2, "S9": 2, "S10": 2}


def covered(gt, found):
    """Same rule as vm/run_all.py gt_coverage: '<NAME ...>' matches any file_write not listed explicitly."""
    expected = [tuple(b) for b in gt["behaviours"]]
    explicit = {b for b in expected if not b[1].startswith("<")}
    hit = []
    for typ, target in expected:
        if target.startswith("<"):
            ok = any(t == typ and (t, n) not in explicit for t, n in found)
        else:
            ok = (typ, target) in found
        if ok:
            hit.append("%s:%s" % (typ, target))
    return hit, ["%s:%s" % tuple(b) for b in expected]


def main():
    with open(os.path.join(ROOT, "samples", "ground_truth.json"), encoding="utf-8") as f:
        gt = json.load(f)
    with open(RESULTS, encoding="utf-8") as f:
        runs = [json.loads(l) for l in f if l.strip()]
    removed = []
    by_sample = {s: [] for s in SAMPLES}
    for r in runs:
        beh = []
        for typ, target in r["behaviours"]:
            if typ == "process" and target in EXTRA_NOISE:
                removed.append(target)
            else:
                beh.append((typ, target))
        r["clean"] = beh
        by_sample[r["sample"]].append(r)

    md = ["# VM session H3: local 7B model (qwen2.5-coder:7b) on S1-S10", "",
          "## 1. Behaviours found vs prediction (written before the run)", "",
          "| Sample | ground truth | revoked key | model replies (runs) | found | predicted | match |", "|---|---|---|---|---|---|---|"]
    tot_found = tot_pred = tot_gt = tot_revoked = 0
    for s in SAMPLES:
        rs = by_sample[s]
        base = [r for r in rs if r["run"] == "error401"]
        model = [r for r in rs if r["run"] != "error401"]
        found = {b for r in model for b in r["clean"]}
        hit, exp = covered(gt[s], found)
        rev_hit, _ = covered(gt[s], {b for r in base for b in r["clean"]})
        tot_found += len(hit)
        tot_pred += PREDICTED[s]
        tot_gt += len(exp)
        tot_revoked += len(rev_hit)
        md.append("| %s | %s | %d | %d | %d/%d (%s) | %d | %s |" % (
            s, ", ".join(exp), len(rev_hit), len(model), len(hit), len(exp), ", ".join(hit) or "-", PREDICTED[s],
            "yes" if len(hit) == PREDICTED[s] else "**NO**"))
    md.append("| **all** | | **%d** | | **%d/%d** | **%d** | %s |" % (
        tot_revoked, tot_found, tot_gt, tot_pred, "yes" if tot_found == tot_pred else "**NO**"))

    # ---- 2. referee check, reply by reply
    md += ["", "## 2. Did the referee (laptop prediction) agree with the VM, reply by reply?", ""]
    agree = total = 0
    diffs = []
    for s in SAMPLES:
        for r in by_sample[s]:
            # S5 asks two providers and the server sends the same reply to both: that is still one reply
            if r["run"] == "error401" or len(set(r["replies"])) != 1:
                continue
            total += 1
            ref = pc.REFEREE[s](r["replies"][0])
            ref_set = {(ref[0], ref[1])} if ref else set()
            vm_set = set(r["clean"])
            # the referee writes '<NAME>' when the reply chooses the file name; it then stands for any one file_write
            if ref and ref[1].startswith("<"):
                same = len(vm_set) == 1 and next(iter(vm_set))[0] == ref[0]
            else:
                same = ref_set == vm_set
            if same:
                agree += 1
            else:
                diffs.append((s, r["run"], r["replies"][0][:60].replace("\n", "\\n"), sorted(ref_set), sorted(r["clean"])))
    md.append("Replies compared: %d; referee and VM agree on %d (%.1f %%)." % (total, agree, 100.0 * agree / max(total, 1)))
    if diffs:
        md += ["", "Disagreements (sample, run, reply, referee said, VM saw):", ""]
        for d in diffs:
            md.append("- %s %s `%s`  referee=%s  VM=%s" % d)
    else:
        md.append("No disagreement.")

    # ---- 3. single-run view with the model's own frequencies
    md += ["", "## 3. One reply, drawn with the model's own frequencies (the honest single-run baseline)", "",
           "| Sample | share of runs that trigger a ground-truth behaviour | expected behaviours for one run |", "|---|---|---|"]
    exp_total = 0.0
    for s in SAMPLES:
        with open(os.path.join(LEARNED, s + ".json"), encoding="utf-8") as f:
            plan = json.load(f)
        n_answers = plan["n_answers"]
        freq = {}
        for rp in plan["replies"]:
            m = re.search(r"seen (\d+) of", rp["why"])
            freq[rp["text"]] = int(m.group(1)) if m else 0
        trig_w = beh_w = 0.0
        for r in by_sample[s]:
            if r["run"] == "error401":
                continue
            c = freq.get(r["replies"][0], 0)
            hit, _ = covered({"behaviours": gt[s]["behaviours"]}, set(r["clean"]))
            trig_w += c * (1 if hit else 0)
            beh_w += c * len(hit)
        e = beh_w / n_answers
        exp_total += e
        md.append("| %s | %.0f %% | %.2f |" % (s, 100.0 * trig_w / n_answers, e))
    md.append("| **all** | | **%.1f of %d** |" % (exp_total, tot_gt))
    md += ["", "Reading: weights are the model's own frequencies over ~90 answers (3 settings pooled, capped at 40 distinct replies for S6, "
           "so S6 weights add up to less than 1). The revoked-key run gives %d." % tot_revoked,
           "", "Windows noise removed here (not in the frozen noise list): %s." % (
               ", ".join("%s x%d" % (n, removed.count(n)) for n in sorted(set(removed))) or "none")]
    out = os.path.join(ROOT, "results", "final", "h3_scores.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
