"""Ablation of Stage 3: which part of the reply learner finds which behaviours?

Each reply of learner v4 carries a "why" tag: v1 (words the binary compares), v2 (prompt-guided), grammar (verb + argument,
scripts), tool call; the local-model replies (v3) are a separate set.  A behaviour counts for a subset of parts if some reply
of those parts triggered it.
  DEV  S1-S15  : laptop referees (explorer/predict_coverage.py, final/referee_blind.py), prediction not VM; model only on S11-S13
  HELD S16-S20 : the recorded VM runs (results/heldout_vm/results_v4 and results_v3), no referee involved
Subsets: v1 | v1+v2 | v1+v2+grammar | v1+v2+grammar+toolcall (= v4) | model alone | v4+model

    python final/ablation_stage3.py   ->  results/final/ablation_stage3.md
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "final"))
import eval_v4_dev as ev          # noqa: E402

NOISE = {"softlandingtask.exe", "microsoftedgeupdate.exe", "wmiadap.exe", "shellexperiencehost.exe", "systemsettings.exe"}
STEPS = [("v1", {"v1"}), ("+v2", {"v1", "v2"}), ("+grammar", {"v1", "v2", "grammar"}), ("+toolcall (= v4)", {"v1", "v2", "grammar", "tool call", "tool calls"})]


def cat(why):
    return why.split(":")[0]


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)["replies"]


def vm_runs(folder):
    out = {}
    with open(os.path.join(ROOT, "results", "heldout_vm", folder, "runs_detail.jsonl"), encoding="utf-8") as f:
        for l in f:
            r = json.loads(l)
            if r["run"].startswith("learned"):
                out.setdefault(r["sample"], {})[int(r["run"][7:])] = {tuple(b) for b in r["behaviours"] if not (b[0] == "process" and b[1] in NOISE)}
    return out


def main():
    gt = ev.load_gt()
    with open(os.path.join(ROOT, "final", "blind_answers2", "answer_sheet.json"), encoding="utf-8") as f:
        gt.update({k: [tuple(b) for b in v["behaviours"]] for k, v in json.load(f).items() if isinstance(v, dict) and "behaviours" in v})
    rows, tot = [], {}
    v4runs, v3runs = vm_runs("results_v4"), vm_runs("results_v3")
    labels = [s[0] for s in STEPS] + ["model alone", "v4 + model"]
    for s in sorted(gt, key=lambda x: int(x[1:])):
        held = int(s[1:]) >= 16
        if held:
            reps = load(os.path.join(ROOT, "explorer", "learned_heldout_v4", s + ".json"))
            found = {}
            for label, cats in STEPS:
                f = set()
                for i, r in enumerate(reps):
                    if cat(r["why"]) in cats:
                        f |= v4runs[s].get(i, set())
                found[label] = f
            m = set()
            for b in v3runs[s].values():
                m |= b
            found["model alone"] = m
            found["v4 + model"] = found["+toolcall (= v4)"] | m
            cell = {k: ev.covered(gt[s], v) for k, v in found.items()}
        else:
            reps = load(os.path.join(ROOT, "explorer", "learned_v4_dev", s + ".json"))
            kinds = [(r.get("kind", "text"), r["text"], cat(r["why"])) for r in reps]
            cell = {}
            for label, cats in STEPS:
                cell[label] = ev.covered(gt[s], ev.found_by(s, [(k, t) for k, t, c in kinds if c in cats]))
            if s in ("S11", "S12", "S13"):
                mrep = ev.replies_from([ev.V3B], s)
                cell["model alone"] = ev.covered(gt[s], ev.found_by(s, mrep))
                cell["v4 + model"] = ev.covered(gt[s], ev.found_by(s, [(k, t) for k, t, c in kinds] + mrep))
            else:
                cell["model alone"] = cell["v4 + model"] = None
        n = len(gt[s])
        for k, v in cell.items():
            if v is not None:
                tot.setdefault((held, k), [0, 0])
                tot[(held, k)][0] += v
                tot[(held, k)][1] += n
        rows.append("| %s%s | %d | %s |" % (s, " (held-out)" if held else "", n, " | ".join("-" if cell[k] is None else str(cell[k]) for k in labels)))
    md = ["# Stage 3 ablation: behaviours found by each part of the reply learner", "",
          "Dev S1-S15: laptop referees (prediction); the model column exists only for S11-S13 (VM-run there). Held-out S16-S20: recorded VM runs. "
          "A part is added to the ones before it; 'model alone' is the set of local-model replies by itself.", "",
          "| Sample | behaviours | " + " | ".join(labels) + " |", "|---|---|" + "---|" * len(labels)] + rows
    md += ["", "**Totals** (dev S1-S15 = 36 behaviours; the model columns cover S11-S13 = 7 only; held-out S16-S20 = 11):", ""]
    for held, name in ((False, "dev"), (True, "held-out")):
        md.append("- %s: " % name + ", ".join("%s %d/%d" % (k, *tot[(held, k)]) for k in labels if (held, k) in tot))
    out = os.path.join(ROOT, "results", "final", "ablation_stage3.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
