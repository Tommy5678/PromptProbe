"""Score the HELD-OUT VM runs (S16-S20), session H1: which ground-truth behaviours did each reply strategy find?

Reads results/blind_vm/results_{generic,v1,v2}/runs_detail.jsonl (+ results/final/v3_blind/... later)
and final/blind_answers/answer_sheet.json.  Same rule as vm/run_all.py gt_coverage: a ground-truth
target like "<NAME chosen by reply>" matches any file_write that is not listed explicitly.

Strategies
  revoked  the error401 run (what a normal sandbox sees)
  generic  the 14 fixed one-reply policies (no knowledge of the sample)
  oracle   hand-written reply scripts (script:*) - written after seeing the answer sheet, upper bound
  v1, v2   replies learned from the binary (results_v1, results_v2)
  v3       replies from a local LLM (only if results/blind_vm/results_v3 exists)

Noise: a Windows background process ("softlandingtask.exe") appeared in some runs and the frozen noise
list in vm/run_all.py does not know it.  It is removed here (EXTRA_NOISE) and every removal is printed;
the frozen tool is not changed.

    python final/score_blind_vm.py        ->  results/final/held_vm_scores.md
"""
import json
import os
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "results", "heldout_vm")
ANSWERS = os.path.join(ROOT, "final", "blind_answers2", "answer_sheet.json")
EXTRA_NOISE = {"softlandingtask.exe", "microsoftedgeupdate.exe", "wmiadap.exe", "shellexperiencehost.exe", "systemsettings.exe"}
SAMPLES = ["S16", "S17", "S18", "S19", "S20"]


def load(folder):
    path = os.path.join(BASE, folder, "runs_detail.jsonl")
    if not os.path.exists(path):
        return []
    with open(path, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def strategy_of(folder, run):
    if run == "error401":
        return "revoked"
    return {"results_generic": "generic", "results_v1": "v1", "results_v2": "v2", "results_v4": "v4", "results_v3": "v3", "results_oracle": "oracle"}[folder]


def clean(behaviours, removed):
    out = []
    for typ, target in behaviours:
        if typ == "process" and target in EXTRA_NOISE:
            removed.append(target)
            continue
        out.append((typ, target))
    return out


def covered(gt, found):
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
    with open(ANSWERS, encoding="utf-8") as f:
        gt = json.load(f)
    found = defaultdict(set)        # (sample, strategy) -> set of behaviours
    nruns = defaultdict(int)
    first_run = {}                  # (sample, strategy, behaviour) -> first run name that produced it
    removed = []
    extra = []                      # behaviours outside the ground truth
    for folder in ("results_generic", "results_v1", "results_v2", "results_v4", "results_v3", "results_oracle"):
        for r in load(folder):
            st = strategy_of(folder, r["run"])
            beh = clean([tuple(b) for b in r["behaviours"]], removed)
            nruns[(r["sample"], st)] += 1
            for b in beh:
                found[(r["sample"], st)].add(b)
                first_run.setdefault((r["sample"], st, b), r["run"])
    strategies = ["revoked", "generic", "v1", "v2", "v4", "v3", "oracle"]
    strategies = [s for s in strategies if any(nruns[(x, s)] for x in SAMPLES)]

    md = ["# Held-out samples S16-S20 in the VM: ground-truth behaviours found", "",
          "Cells: found / total ground truth. Behaviours listed are after removing Windows noise (see below).", "",
          "| Sample | ground truth | " + " | ".join("%s (runs)" % s for s in strategies) + " |",
          "|---|---|" + "---|" * len(strategies)]
    totals = defaultdict(int)
    total_gt = 0
    for s in SAMPLES:
        row = []
        for st in strategies:
            hit, exp = covered(gt[s], found[(s, st)])
            totals[st] += len(hit)
            row.append("%d/%d (%d)" % (len(hit), len(exp), nruns[(s, st)]))
        total_gt += len(exp)
        md.append("| %s | %s | %s |" % (s, ", ".join(exp), " | ".join(row)))
    md.append("| **all** | %d | %s |" % (total_gt, " | ".join("**%d/%d**" % (totals[st], total_gt) for st in strategies)))
    md.append("")
    md.append("## Which behaviours, and the first run that produced them")
    md.append("")
    for s in SAMPLES:
        md.append("**%s** (answer sheet: %s)" % (s, "; ".join("%s:%s" % tuple(b) for b in gt[s]["behaviours"])))
        for st in strategies:
            hit, _ = covered(gt[s], found[(s, st)])
            items = sorted(found[(s, st)])
            ex = [("%s:%s" % b) for b in items if ("%s:%s" % b) not in hit and not any(
                t.startswith("file_write:<") and b[0] == "file_write" for t in ["%s:%s" % tuple(x) for x in gt[s]["behaviours"]])]
            md.append("- %s: %s%s" % (st, ", ".join("%s:%s [%s]" % (b[0], b[1], first_run[(s, st, b)]) for b in items) or "nothing",
                                      ("   (outside the ground truth: %s)" % ", ".join(ex)) if ex else ""))
        md.append("")
    md.append("Windows noise removed here (not in the frozen noise list): %s." % (
        ", ".join(sorted({"%s x%d" % (n, removed.count(n)) for n in set(removed)})) or "none"))
    out = os.path.join(ROOT, "results", "final", "held_vm_scores.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
