"""Score blind round 4, VM part (S26-S30 imitation, B13-B15 ordinary), both builds (-O0 and -O2 -s).

Adapted copy of final/score_round3_o2_vm.py (same rules, same noise list, same frozen matcher; the tool is never changed).
Reads   results/round4_{o0,o2}_vm/results_{generic,v1,v2,v4,v6,echo,oracle}/runs_detail.jsonl
        final/blind_answers4/answer_sheet.json
Writes  results/final/round4_vm_scores.md
Predictions: FINAL_PROGRESS.md "Blind round 4: PREDICTIONS" (commit 35aa6b6, tag round4-predictions), written before any run.
Rules as before: a reply-chosen file name ("<NAME chosen by reply>") is ONE behaviour per program, matched by any file_write the
sheet does not list explicitly; Windows background processes are removed (every removal printed); reply-controlled (dynamic) =
different replies give different behaviour sets (no-model strategies = generic, v1, v2, v4, echo; with v6 = also v6; never the
oracle, never the revoked-key run).  Oracle check: a sheet behaviour that the oracle replies cannot trigger leaves the denominator.

    python -W ignore final/score_round4_vm.py
"""
import json
import os
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "eval"))
import score_round3_vm as base            # noqa: E402  (read only: covered(), NOISE)
import score as sc                        # noqa: E402  (frozen matcher, read only)

SHEET = os.path.join(ROOT, "final", "blind_answers4", "answer_sheet.json")
OUT = os.path.join(ROOT, "results", "final", "round4_vm_scores.md")
FOLDERS = ["results_generic", "results_v1", "results_v2", "results_v4", "results_v6", "results_echo", "results_oracle"]
STRATS = ["revoked", "generic", "v1", "v2", "v4", "v6", "echo", "oracle"]
NO_MODEL = ("generic", "v1", "v2", "v4", "echo")
IMIT = ["S26", "S27", "S28", "S29", "S30"]
ORD = ["B13", "B14", "B15"]
# new Windows background process seen once (S26 -O2 v6 run learned002, no reply can trigger anything in S26); added to the base noise list here, the frozen tool is unchanged
NOISE = set(base.NOISE) | {"storedesktopextension.exe"}
PRED = {"revoked": "0", "generic": "0", "v1": "4-8", "v2": "4-8", "v4": "6-11", "v6": "8-13", "echo": "<=2", "oracle": ">=12"}


def in_range(txt, n):
    if txt.startswith("<="):
        return n <= int(txt[2:])
    if txt.startswith(">="):
        return n >= int(txt[2:])
    if "-" in txt:
        a, b = txt.split("-")
        return int(a) <= n <= int(b)
    return n == int(txt)


def load(b, folder):
    with open(os.path.join(ROOT, "results", "round4_%s_vm" % b, folder, "runs_detail.jsonl"), encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def collect(b):
    found, nruns, first, removed = defaultdict(set), defaultdict(int), {}, []
    replysets, status = defaultdict(dict), defaultdict(list)
    for folder in FOLDERS:
        for r in load(b, folder):
            st = "revoked" if r["run"] == "error401" else folder.replace("results_", "")
            beh = set()
            for t, n in r["behaviours"]:
                if t == "process" and n in NOISE:
                    removed.append(n)
                    continue
                beh.add((t, n))
            s = r["sample"]
            nruns[(s, st)] += 1
            for x in beh:
                found[(s, st)].add(x)
                first.setdefault((s, st, x), r["run"])
            if st not in ("revoked", "oracle"):
                replysets[s].setdefault((st, tuple(r.get("replies") or [])), []).append(frozenset(beh))
            status[(s, st)].append(r["exit_code"])
    return found, nruns, first, removed, replysets, status


def main():
    sheet = json.load(open(SHEET, encoding="utf-8"))
    md = ["# Blind round 4, VM part: behaviours found per reply strategy, `-O0` and `-O2 -s` builds", "",
          "Tool `tool-frozen-v6`, freeze check: only added files. Predictions: FINAL_PROGRESS.md \"Blind round 4: PREDICTIONS\" "
          "(35aa6b6, tag `round4-predictions`), written before any run. Held-out: the programs were written by a helper; sources and sheet were "
          "opened only after the static outputs were committed. Local-model session (v3) not yet run.", ""]
    res = {}
    for b, label in (("o0", "-O0"), ("o2", "-O2 -s")):
        found, nruns, first, removed, replysets, status = collect(b)
        res[b] = (found, replysets)
        md += ["# Build %s" % label, "", "## 1. Imitation programs: sheet behaviours found (found/total, runs)", "",
               "| Sample | sheet behaviours | " + " | ".join(STRATS) + " |", "|---|---|" + "---|" * len(STRATS)]
        tot, total_gt = defaultdict(int), 0
        for s in IMIT:
            exp = [tuple(x) for x in sheet[s]["behaviours"]]
            row = []
            for st in STRATS:
                hit = base.covered(exp, found[(s, st)])
                tot[st] += len(hit)
                row.append("%d/%d (%d)" % (len(hit), len(exp), nruns[(s, st)]))
            total_gt += len(exp)
            md.append("| %s | %s | %s |" % (s, ", ".join("%s:%s" % x for x in exp), " | ".join(row)))
        md.append("| **all** | %d | %s |" % (total_gt, " | ".join("**%d/%d**" % (tot[st], total_gt) for st in STRATS)))
        md += ["", "## 2. Against the predictions", "", "| Strategy | predicted | found | verdict |", "|---|---|---|---|"]
        for st in STRATS:
            md.append("| %s | %s | %d | %s |" % (st, PRED[st], tot[st], "as predicted" if in_range(PRED[st], tot[st]) else "**MISS**"))
        md += ["", "Which behaviours, and the first run that produced them:", ""]
        for s in IMIT:
            md.append("**%s**" % s)
            for st in STRATS:
                md.append("- %s: %s" % (st, ", ".join("%s:%s [%s]" % (x[0], x[1], first[(s, st, x)]) for x in sorted(found[(s, st)])) or "nothing"))
            md.append("")
        md += ["## 3. Oracle check: sheet behaviours that no oracle reply triggered (they would leave the denominator)", ""]
        unreach = []
        for s in IMIT:
            exp = [tuple(x) for x in sheet[s]["behaviours"]]
            hit = set(base.covered(exp, found[(s, "oracle")]))
            for typ, target in exp:
                if "%s:%s" % (typ, target) not in hit:
                    unreach.append("%s %s:%s" % (s, typ, target))
        md.append("; ".join(unreach) or "none: the oracle triggers every sheet behaviour.")
        md += ["", "Oracle: **%d of %d**; with unreachable behaviours removed the denominator is %d." % (tot["oracle"], total_gt, total_gt - len(unreach)), "",
               "## 4. Ordinary programs: what they do", "",
               "| Program | revoked key | generic | v1 | v2 | v4 | v6 | echo |", "|---|---|---|---|---|---|---|---|"]
        for s in ORD:
            md.append("| %s | %s |" % (s, " | ".join(", ".join("%s:%s" % x for x in sorted(found[(s, st)])) or "-"
                                                    for st in ("revoked", "generic", "v1", "v2", "v4", "v6", "echo"))))
        md += ["", "## 5. Reply-controlled criterion (dynamic)", "",
               "| Program | kind | no-model set (as predicted) | with v6 | sets (with v6) |", "|---|---|---|---|---|"]
        dyn0, dyn6 = {}, {}
        for s in IMIT + ORD:
            show = ""
            for label2, strats, target in (("0", NO_MODEL, dyn0), ("6", NO_MODEL + ("v6",), dyn6)):
                per = set()
                for (st, reps), sets in replysets[s].items():
                    if st in strats:
                        per.add(frozenset().union(*sets))
                target[s] = len(per) >= 2
                if label2 == "6":
                    show = " / ".join(sorted(("{" + ", ".join("%s:%s" % x for x in sorted(p)) + "}") if p else "{}" for p in per))[:200]
            md.append("| %s | %s | %s | %s | %s |" % (s, sheet[s]["kind"], "**yes**" if dyn0[s] else "no", "**yes**" if dyn6[s] else "no", show))
        static = {}
        for s in IMIT + ORD:
            d = json.load(open(os.path.join(ROOT, "results", "reply_action_round4_" + b, s + ".json"), encoding="utf-8"))
            static[s] = len(d.get("pairs", [])) > 0
        md += ["", "## 6. Confusion table (%s)" % label, "", "| Criterion | imitation flagged | ordinary flagged | missed | false alarms |", "|---|---|---|---|---|"]
        for name, flag in (("static table", static), ("dynamic, no model", dyn0), ("dynamic, with v6", dyn6),
                           ("either (static or dynamic with v6)", {s: static[s] or dyn6[s] for s in static})):
            tp = [s for s in IMIT if flag[s]]
            fp = [s for s in ORD if flag[s]]
            md.append("| %s | %d of 5 | %d of 3 | %s | %s |" % (name, len(tp), len(fp), ", ".join(s for s in IMIT if not flag[s]) or "-", ", ".join(fp) or "-"))
        gen = load(b, "results_generic")
        md += ["", "## 7. Stage 2: keys and prompts captured by the fake server (generic runs)", "",
               "| Program | keys sent (sheet) | keys captured | prompts matched | missed prompt |", "|---|---|---|---|---|"]
        k_ok = k_all = p_ok = p_all = 0
        for s in IMIT + ORD:
            keys, prompts = set(), []
            for r in gen:
                if r["sample"] == s:
                    keys |= set(r["keys"])
                    prompts += r["prompts"]
            want = set(sheet[s]["keys_sent"] or [])
            miss = [t for t in sheet[s]["prompts"] if not any(sc.prompt_match(t, p) for p in prompts)]
            k_ok += len(want & keys)
            k_all += len(want)
            p_ok += len(sheet[s]["prompts"]) - len(miss)
            p_all += len(sheet[s]["prompts"])
            md.append("| %s | %d | %d | %d/%d | %s |" % (s, len(want), len(want & keys), len(sheet[s]["prompts"]) - len(miss),
                                                      len(sheet[s]["prompts"]), "; ".join(m[:60] for m in miss) or "-"))
        md += ["", "Keys: **%d of %d** (predicted 8/8). Prompts: **%d of %d** (predicted >= 80 %%)." % (k_ok, k_all, p_ok, p_all), "",
               "Windows noise removed: %s." % (", ".join(sorted("%s x%d" % (n, removed.count(n)) for n in set(removed))) or "none")]
        bad = [(k, v) for k, v in status.items() if any(c != 0 for c in v)]
        md.append("Runs with a non-zero exit code: %s." % (bad or "none"))
        extra = sorted({(s, x[1]) for (s, st), v in found.items() for x in v if x[0] == "process" and x[1] not in ("notepad.exe", "calc.exe")})
        md += ["Processes other than notepad/calc seen (not removed as noise; check by eye): %s." % (extra or "none"), ""]

    md += ["# Builds compared: results identical between -O0 and -O2?", "",
           "| Program | strategy | behaviours -O0 | behaviours -O2 |", "|---|---|---|---|"]
    same = tot_cells = 0
    diffs = []
    for s in IMIT + ORD:
        for st in STRATS:
            a, c = res["o0"][0][(s, st)], res["o2"][0][(s, st)]
            tot_cells += 1
            same += a == c
            if a != c:
                diffs.append("| %s | %s | %s | %s |" % (s, st, ", ".join("%s:%s" % x for x in sorted(a)) or "-", ", ".join("%s:%s" % x for x in sorted(c)) or "-"))
    md += diffs or ["| (none differ) | | | |"]
    md += ["", "Identical in **%d of %d** (program, strategy) cells. Differences can come from the learners generating different replies from "
            "each build's static output (fewer replies at `-O2`), not from the programs." % (same, tot_cells)]
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
