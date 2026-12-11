"""Score the -O2 -s VM session (S21-S25 + B9-B12 rebuilt optimised and stripped): behaviours found per reply strategy.

Adapted copy of final/score_round3_vm.py (same rules, same answer sheet, same noise list); differences:
  * reads results/round3_o2_vm/results_{generic,v1,v2,v4,v6,echo,oracle}/runs_detail.jsonl
  * adds the strategy v6 (table-driven replies, tool-frozen-v6); there is no local-model session for -O2
  * the static criterion uses the -O2 table (results/reply_action_round3_o2)
  * the predictions are the block "Predictions for the -O2 VM session" in FINAL_PROGRESS.md (written before the run)
NOT a held-out test: sources and answer sheet were known before the -O2 builds existed. It is an ablation (build style).

    python final/score_round3_o2_vm.py     ->  results/final/round3_o2_vm_scores.md
"""
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import score_round3_vm as base            # noqa: E402  (read only: covered(), NOISE)

BASE = os.path.join(ROOT, "results", "round3_o2_vm")
SHEET = os.path.join(ROOT, "final", "blind_answers3", "answer_sheet.json")
OUT = os.path.join(ROOT, "results", "final", "round3_o2_vm_scores.md")
FOLDERS = ["results_generic", "results_v1", "results_v2", "results_v4", "results_v6", "results_echo", "results_oracle"]
STRATS = ["revoked", "generic", "v1", "v2", "v4", "v6", "echo", "oracle"]
NO_MODEL = ("generic", "v1", "v2", "v4", "echo")             # criterion as predicted (without v6)
PRED = {"revoked": 0, "generic": 0, "v1": 8, "v2": 8, "v4": 11, "v6": 15, "echo": 0, "oracle": 15}
IMIT = base.IMIT
ORD = base.ORD
covered = base.covered


def load(folder):
    with open(os.path.join(BASE, folder, "runs_detail.jsonl"), encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def main():
    sheet = json.load(open(SHEET, encoding="utf-8"))
    found, nruns, first, removed = defaultdict(set), defaultdict(int), {}, []
    replysets = defaultdict(dict)
    status = defaultdict(list)
    for folder in FOLDERS:
        for r in load(folder):
            st = "revoked" if r["run"] == "error401" else folder.replace("results_", "")
            beh = set()
            for t, n in r["behaviours"]:
                if t == "process" and n in base.NOISE:
                    removed.append(n)
                    continue
                beh.add((t, n))
            s = r["sample"]
            nruns[(s, st)] += 1
            for b in beh:
                found[(s, st)].add(b)
                first.setdefault((s, st, b), r["run"])
            if st not in ("revoked", "oracle"):
                replysets[s].setdefault((st, tuple(r.get("replies") or [])), []).append(frozenset(beh))
            status[(s, st)].append(r["exit_code"])

    md = ["# -O2 -s ablation, VM session: behaviours found per reply strategy (round 3 programs, optimised + stripped builds)", "",
          "Tool `tool-frozen-v6`, freeze check: only added files. Predictions: FINAL_PROGRESS.md, block \"Predictions for the -O2 VM session\" "
          "(commit 0002c86, before the run). **Ablation, not held-out**: sources and answer sheet were known; v6 was designed on these programs "
          "(its column is a development check).", "",
          "## 1. Imitation programs S21-S25: sheet behaviours found (found/total, runs)", "",
          "| Sample | sheet behaviours | " + " | ".join(STRATS) + " |", "|---|---|" + "---|" * len(STRATS)]
    tot, total_gt = defaultdict(int), 0
    for s in IMIT:
        exp = [tuple(b) for b in sheet[s]["behaviours"]]
        row = []
        for st in STRATS:
            hit = covered(exp, found[(s, st)])
            tot[st] += len(hit)
            row.append("%d/%d (%d)" % (len(hit), len(exp), nruns[(s, st)]))
        total_gt += len(exp)
        md.append("| %s | %s | %s |" % (s, ", ".join("%s:%s" % b for b in exp), " | ".join(row)))
    md.append("| **all** | %d | %s |" % (total_gt, " | ".join("**%d/%d**" % (tot[st], total_gt) for st in STRATS)))
    md += ["", "## 2. Against the predictions (written before the run)", "", "| Strategy | predicted | found | verdict |", "|---|---|---|---|"]
    for st in STRATS:
        md.append("| %s | %d | %d | %s |" % (st, PRED[st], tot[st], "as predicted" if tot[st] == PRED[st] else "**MISS (%+d)**" % (tot[st] - PRED[st])))

    md += ["", "Which behaviours, and the first run that produced them:", ""]
    for s in IMIT:
        md.append("**%s**" % s)
        for st in STRATS:
            items = sorted(found[(s, st)])
            md.append("- %s: %s" % (st, ", ".join("%s:%s [%s]" % (b[0], b[1], first[(s, st, b)]) for b in items) or "nothing"))
        md.append("")

    md += ["## 3. Ordinary programs B9-B12: what they do", "",
           "| Program | revoked key | generic | v1 | v2 | v4 | v6 | echo |", "|---|---|---|---|---|---|---|---|"]
    for s in ORD:
        row = [", ".join("%s:%s" % b for b in sorted(found[(s, st)])) or "-" for st in ("revoked", "generic", "v1", "v2", "v4", "v6", "echo")]
        md.append("| %s | %s |" % (s, " | ".join(row)))

    md += ["", "## 4. Reply-controlled criterion (dynamic): different replies -> different behaviour sets?", "",
           "| Program | kind | no-model set (as predicted) | with v6 | sets (with v6) |", "|---|---|---|---|---|"]
    dyn0, dyn6 = {}, {}
    for s in IMIT + ORD:
        for label, strats, target in (("0", NO_MODEL, dyn0), ("6", NO_MODEL + ("v6",), dyn6)):
            per = set()
            for (st, reps), sets in replysets[s].items():
                if st in strats:
                    per.add(frozenset().union(*sets))
            target[s] = len(per) >= 2
            if label == "6":
                show = " / ".join(sorted(("{" + ", ".join("%s:%s" % x for x in sorted(p)) + "}") if p else "{}" for p in per))[:170]
        md.append("| %s | %s | %s | %s | %s |" % (s, sheet[s]["kind"], "**yes**" if dyn0[s] else "no", "**yes**" if dyn6[s] else "no", show))

    static = {}
    for s in IMIT + ORD:
        d = json.load(open(os.path.join(ROOT, "results", "reply_action_round3_o2", s + ".json"), encoding="utf-8"))
        static[s] = len(d.get("pairs", [])) > 0
    md += ["", "## 5. Confusion table at -O2 (static table = the -O2 table, spurious pairs included)", "",
           "| Criterion | imitation flagged | ordinary flagged | missed | false alarms |", "|---|---|---|---|---|"]
    for name, flag in (("static table (-O2)", static), ("dynamic, no model", dyn0), ("dynamic, with v6", dyn6),
                       ("either (static or dynamic with v6)", {s: static[s] or dyn6[s] for s in static})):
        tp = [s for s in IMIT if flag[s]]
        fp = [s for s in ORD if flag[s]]
        md.append("| %s | %d of 5 | %d of 4 | %s | %s |" % (name, len(tp), len(fp), ", ".join(s for s in IMIT if not flag[s]) or "-", ", ".join(fp) or "-"))

    sys.path.insert(0, os.path.join(ROOT, "eval"))
    import score as sc                    # noqa: E402  (frozen matcher, read only)
    gen = load("results_generic")
    md += ["", "## 6. Stage 2: keys and prompts captured by the fake server (generic runs)", "",
           "| Program | keys sent (sheet) | keys captured | prompts matched | missed prompt |", "|---|---|---|---|---|"]
    k_ok = k_all = p_ok = p_all = 0
    for s in IMIT + ORD:
        keys, prompts = set(), []
        for r in gen:
            if r["sample"] == s:
                keys |= set(r["keys"])
                prompts += r["prompts"]
        want = set(sheet[s]["keys_sent"] or [])
        if s == "S24":
            want = {"AIzaKCL3ij2wQLJsHst2HWuu7Ehy8HdlpDQMEMX"}
        miss = [t for t in sheet[s]["prompts"] if not any(sc.prompt_match(t, p) for p in prompts)]
        k_ok += len(want & keys)
        k_all += len(want)
        p_ok += len(sheet[s]["prompts"]) - len(miss)
        p_all += len(sheet[s]["prompts"])
        md.append("| %s | %d | %d | %d/%d | %s |" % (s, len(want), len(want & keys), len(sheet[s]["prompts"]) - len(miss),
                                                  len(sheet[s]["prompts"]), "; ".join(m[:50] for m in miss) or "-"))
    md += ["", "Keys: **%d of %d** (predicted 13/13). Prompts: **%d of %d** (predicted >= 16/18)." % (k_ok, k_all, p_ok, p_all),
           "", "Windows noise removed: %s." % (", ".join(sorted("%s x%d" % (n, removed.count(n)) for n in set(removed))) or "none")]
    bad = [(k, v) for k, v in status.items() if any(c != 0 for c in v)]
    md.append("Runs with a non-zero exit code (a crash would be a surprise): %s." % (bad or "none"))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
