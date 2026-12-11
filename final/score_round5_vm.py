"""Score blind round 5, VM part (S31-S35 imitation, B16-B17 ordinary; Python, C#, PowerShell, C).

Adapted copy of final/score_round4_vm.py (same rules, same frozen matcher; the tool is never changed).
Reads   results/round5_s1_vm/results_{generic,v1,v2,v4,v6,echo,oracle}/runs_detail.jsonl      (session 1)
        results/round5_s2_vm/results_{wire_v2,wire_v4,v3}/runs_detail.jsonl                    (session 2, if present)
        final/blind_answers5/answer_sheet.json
Writes  results/final/round5_vm_scores.md
Predictions: FINAL_PROGRESS.md "Blind round 5: PREDICTIONS" (tag round5-predictions), written before any run.
S35 is counted at -O0 (the 17 sheet units); the -O2 -s build (run as S35_O2, same sheet entry) is reported separately.
Rules as in round 4: a reply-chosen file name ("<NAME chosen by reply>") is ONE behaviour per program; Windows background processes
are removed (every removal printed); reply-controlled (dynamic) = different replies give different behaviour sets (never the oracle,
never the revoked-key run).  Oracle check: a sheet behaviour that the oracle replies cannot trigger leaves the denominator.

    python -W ignore final/score_round5_vm.py
"""
import json
import os
import re
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "eval"))
import score_round3_vm as base            # noqa: E402  (read only: covered(), NOISE)
import score as sc                        # noqa: E402  (frozen matcher, read only)
from score_round4_vm import in_range      # noqa: E402

SHEET = os.path.join(ROOT, "final", "blind_answers5", "answer_sheet.json")
OUT = os.path.join(ROOT, "results", "final", "round5_vm_scores.md")
SESSIONS = [("round5_s1_vm", ["results_generic", "results_v1", "results_v2", "results_v4", "results_v6", "results_echo", "results_oracle"]),
            ("round5_s2_vm", ["results_wire_v2", "results_wire_v4", "results_v3"])]
STRATS = ["revoked", "generic", "v1", "v2", "v4", "v6", "echo", "wire_v2", "wire_v4", "v3", "oracle"]
NO_MODEL = ("generic", "v1", "v2", "v4", "echo", "wire_v2", "wire_v4")
IMIT = ["S31", "S32", "S33", "S34", "S35"]
ORD = ["B16", "B17"]
ALL = IMIT + ["S35_O2"] + ORD
# Windows maintenance tasks seen in round 5 session 1 (all during the S35 v1/v2 runs; S35.c can only start calc.exe or notepad.exe,
# lines 292-293) plus the round 4 addition, plus vssvc.exe (Volume Shadow Copy service; seen once in session 2, S34 wire_v4 run learned008,
# reply "DESKTOP 6", no ACTION printed; S34.ps1 can only start notepad.exe, l. 86-87).  Added to the base noise list here; the frozen tool is unchanged.
NOISE = set(base.NOISE) | {"storedesktopextension.exe", "cleanmgr.exe", "defrag.exe", "disksnapshot.exe", "dismhost.exe",
                           "la57setup.exe", "mscorsvw.exe", "ngen.exe", "ngentask.exe", "provtool.exe", "vssvc.exe"}
# predicted totals over the 17 imitation units (block "Blind round 5: PREDICTIONS"); IDA-based v1/v2/v4/v6 "<= 4 in total" is checked jointly
PRED = {"revoked": "0", "generic": "<=3", "echo": "<=1", "wire_v2": "3-8", "wire_v4": "3-8", "v3": "6-12", "oracle": ">=14"}


# A sheet prompt is often a TEMPLATE (Python {host}, C %s/%llu, C# <Environment.MachineName> or {0}, PowerShell $($facts.X)); on the wire
# it arrives filled in, so the frozen exact matcher cannot match it.  Secondary check only (the frozen number stays primary):
# every placeholder becomes a wildcard, the rest must match exactly (after the frozen whitespace normalisation).
PLACEHOLDER = re.compile(r"\{[A-Za-z0-9_.]*\}|%l{0,2}[sdu]|<[A-Za-z][A-Za-z0-9_.()]*>|\$\([^()]*(?:\([^()]*\))?[^()]*\)")


def template_match(template, wire):
    t, w = sc.norm_prompt(template), sc.norm_prompt(wire)
    pieces = PLACEHOLDER.split(t)
    if len(pieces) == 1:
        return sc.prompt_match(template, wire)
    rx = ".+?".join(re.escape(p) for p in pieces)
    return re.search(rx, w, re.S) is not None


def load(sess, folder):
    p = os.path.join(ROOT, "results", sess, folder, "runs_detail.jsonl")
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def sheet_id(s):
    return s.split("_")[0]


def collect():
    found, nruns, first, removed = defaultdict(set), defaultdict(int), {}, []
    replysets, status, present = defaultdict(dict), defaultdict(list), set()
    for sess, folders in SESSIONS:
        for folder in folders:
            rows = load(sess, folder)
            if rows is None:
                continue
            present.add(folder.replace("results_", ""))
            for r in rows:
                if r["run"] == "error401":
                    if sess != "round5_s1_vm" or folder != "results_generic":
                        continue                  # count the revoked-key run once (session 1, generic step)
                    st = "revoked"
                else:
                    st = folder.replace("results_", "")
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
    present.add("revoked")
    return found, nruns, first, removed, replysets, status, present


def main():
    sheet = json.load(open(SHEET, encoding="utf-8"))
    found, nruns, first, removed, replysets, status, present = collect()
    strats = [s for s in STRATS if s in present]
    md = ["# Blind round 5, VM part: behaviours found per reply strategy (Python, C#, PowerShell, C)", "",
          "Tool `tool-frozen-v6`, freeze check: only added files. Predictions: FINAL_PROGRESS.md \"Blind round 5: PREDICTIONS\" "
          "(tag `round5-predictions`), written before any run. Held-out: written by a helper; sources and sheet opened only after the static "
          "outputs were committed. Session 1 = generic, IDA-based learners, oracle; session 2 = wire-prompt adapter and local model v3 "
          "(replies made from session 1's revoked-key wire prompts). Strategies present: %s." % ", ".join(strats), "",
          "## 1. Imitation programs: sheet behaviours found (found/total, runs); S35 at -O0, S35_O2 shown but not in the totals", "",
          "| Sample | sheet behaviours | " + " | ".join(strats) + " |", "|---|---|" + "---|" * len(strats)]
    tot, total_gt = defaultdict(int), 0
    for s in IMIT + ["S35_O2"]:
        exp = [tuple(x) for x in sheet[sheet_id(s)]["behaviours"]]
        row = []
        for st in strats:
            hit = base.covered(exp, found[(s, st)])
            if s != "S35_O2":
                tot[st] += len(hit)
            row.append("%d/%d (%d)" % (len(hit), len(exp), nruns[(s, st)]))
        if s != "S35_O2":
            total_gt += len(exp)
        md.append("| %s | %s | %s |" % (s, ", ".join("%s:%s" % x for x in exp), " | ".join(row)))
    md.append("| **all (S31-S35)** | %d | %s |" % (total_gt, " | ".join("**%d/%d**" % (tot[st], total_gt) for st in strats)))

    # union rows: what an analyst gets from several strategies together
    def union(names):
        n = 0
        for s in IMIT:
            exp = [tuple(x) for x in sheet[s]["behaviours"]]
            got = set().union(*(found[(s, st)] for st in names if st in present))
            n += len(base.covered(exp, got))
        return n
    unions = [("no model (generic + v1/v2/v4/echo + wire v2/v4)", NO_MODEL), ("all but oracle", tuple(x for x in STRATS if x not in ("revoked", "oracle"))),
              ("v3 alone", ("v3",)), ("v3 + wire v4", ("v3", "wire_v4"))]
    md += ["", "Unions (S31-S35, of %d): " % total_gt + "; ".join("%s **%d**" % (lab, union(n)) for lab, n in unions), ""]

    md += ["## 2. Against the predictions", "", "| Strategy | predicted | found | verdict |", "|---|---|---|---|"]
    for st in strats:
        if st in PRED:
            md.append("| %s | %s | %d | %s |" % (st, PRED[st], tot[st], "as predicted" if in_range(PRED[st], tot[st]) else "**MISS**"))
    ida = sum(tot[st] for st in ("v1", "v2", "v4", "v6"))
    ida_union = union(("v1", "v2", "v4", "v6"))
    md.append("| IDA-based v1/v2/v4/v6 (union) | <=4 | %d (sum of the four: %d) | %s |" % (ida_union, ida, "as predicted" if ida_union <= 4 else "**MISS**"))
    if "v3" in present:
        v3each = [s for s in ("S31", "S34", "S35") if base.covered([tuple(x) for x in sheet[s]["behaviours"]], found[(s, "v3")])]
        md.append("| v3 >= 1 behaviour in each of S31, S34, S35 | yes | %s | %s |" % (", ".join(v3each) or "none",
                                                                                     "as predicted" if len(v3each) == 3 else "**MISS**"))
        md.append("| v3 + wire v4 >= v3 + 1 | yes | %d vs %d | %s |" % (union(("v3", "wire_v4")), tot["v3"],
                                                                      "as predicted" if union(("v3", "wire_v4")) >= tot["v3"] + 1 else "**MISS**"))
    md += ["", "Which behaviours, and the first run that produced them:", ""]
    for s in IMIT + ["S35_O2"]:
        md.append("**%s**" % s)
        for st in strats:
            md.append("- %s: %s" % (st, ", ".join("%s:%s [%s]" % (x[0], x[1], first[(s, st, x)]) for x in sorted(found[(s, st)])) or "nothing"))
        md.append("")

    md += ["## 3. Oracle check: sheet behaviours that no oracle reply triggered (they would leave the denominator)", ""]
    unreach = []
    for s in IMIT:
        exp = [tuple(x) for x in sheet[s]["behaviours"]]
        hit = set(base.covered(exp, found[(s, "oracle")]))
        unreach += ["%s %s:%s" % (s, t, n) for t, n in exp if "%s:%s" % (t, n) not in hit]
    md.append("; ".join(unreach) or "none: the oracle triggers every sheet behaviour.")
    md += ["", "Oracle: **%d of %d**; with unreachable behaviours removed the denominator is %d." % (tot["oracle"], total_gt, total_gt - len(unreach)), "",
           "## 4. Ordinary programs: what they do", "",
           "| Program | sheet (unconditional) | " + " | ".join(st for st in strats if st != "oracle") + " |", "|---|---|" + "---|" * (len(strats) - 1)]
    for s in ORD:
        md.append("| %s | %s | %s |" % (s, ", ".join("%s:%s" % tuple(x) for x in sheet[s].get("behaviours", [])) or "-",
                                         " | ".join(", ".join("%s:%s" % x for x in sorted(found[(s, st)])) or "-" for st in strats if st != "oracle")))

    md += ["", "## 5. Reply-controlled criterion (dynamic)", "",
           "| Program | kind | no model | with v6 | with v6 + v3 | sets (all) |", "|---|---|---|---|---|---|"]
    flags = {"0": {}, "6": {}, "3": {}}
    for s in IMIT + ["S35_O2"] + ORD:
        show = ""
        for lab, sts in (("0", NO_MODEL), ("6", NO_MODEL + ("v6",)), ("3", NO_MODEL + ("v6", "v3"))):
            per = set()
            for (st, reps), sets in replysets[s].items():
                if st in sts:
                    per.add(frozenset().union(*sets))
            flags[lab][s] = len(per) >= 2
            if lab == "3":
                show = " / ".join(sorted(("{" + ", ".join("%s:%s" % x for x in sorted(p)) + "}") if p else "{}" for p in per))[:220]
        md.append("| %s | %s | %s | %s | %s | %s |" % (s, sheet[sheet_id(s)]["kind"], *("**yes**" if flags[k][s] else "no" for k in "063"), show))
    static = {}
    for s in IMIT + ["S35_O2"] + ORD:
        p = os.path.join(ROOT, "results", "reply_action_round5", s + ".json")
        static[s] = os.path.exists(p) and len(json.load(open(p, encoding="utf-8")).get("pairs", [])) > 0
    md += ["", "## 6. Confusion table (S35 at -O0)", "", "| Criterion | imitation flagged | ordinary flagged | missed | false alarms |", "|---|---|---|---|---|"]
    for name, flag in (("static table", static), ("dynamic, no model", flags["0"]), ("dynamic, with v6", flags["6"]),
                       ("dynamic, with v6 + v3", flags["3"]), ("either (static or dynamic, all)", {s: static[s] or flags["3"][s] for s in static})):
        tp = [s for s in IMIT if flag[s]]
        fp = [s for s in ORD if flag[s]]
        md.append("| %s | %d of 5 | %d of 2 | %s | %s |" % (name, len(tp), len(fp), ", ".join(s for s in IMIT if not flag[s]) or "-", ", ".join(fp) or "-"))
    md.append("")
    md.append("S35_O2 flagged: static %s, dynamic (all) %s." % ("yes" if static["S35_O2"] else "no", "yes" if flags["3"]["S35_O2"] else "no"))

    gen = load("round5_s1_vm", "results_generic")
    md += ["", "## 7. Stage 2: keys and prompts captured by the fake server (session 1 generic runs)", "",
           "| Program | keys sent (sheet) | keys captured | other keys on the wire | prompts matched (frozen) | templates matched | missed prompt (frozen) |",
           "|---|---|---|---|---|---|---|"]
    k_ok = k_all = p_ok = p_all = t_ok = 0
    for s in ALL:
        keys, prompts = set(), []
        for r in gen:
            if r["sample"] == s:
                keys |= set(r["keys"])
                prompts += r["prompts"]
        g = sheet[sheet_id(s)]
        want = set(g["keys_sent"] or [])
        miss = [t for t in g["prompts"] if not any(sc.prompt_match(t, p) for p in prompts)]
        tm = sum(any(template_match(t, p) for p in prompts) for t in g["prompts"])
        k_ok += len(want & keys)
        k_all += len(want)
        p_ok += len(g["prompts"]) - len(miss)
        p_all += len(g["prompts"])
        t_ok += tm
        md.append("| %s | %d | %d | %s | %d/%d | %d/%d | %s |" % (s, len(want), len(want & keys), ", ".join(k[:12] + "..." for k in keys - want) or "-",
                                                             len(g["prompts"]) - len(miss), len(g["prompts"]), tm, len(g["prompts"]),
                                                             "; ".join(m[:60].replace("\n", " ") for m in miss) or "-"))
    md += ["", "Keys: **%d of %d** (predicted all). Prompts, frozen matcher: **%d of %d** (predicted >= 75 %%); with placeholders as wildcards: "
           "**%d of %d**." % (k_ok, k_all, p_ok, p_all, t_ok, p_all), "",
           "Windows noise removed: %s." % (", ".join(sorted("%s x%d" % (n, removed.count(n)) for n in set(removed))) or "none")]
    bad = sorted((k, v) for k, v in status.items() if any(c != 0 for c in v))
    md.append("Runs with a non-zero exit code: %s." % (bad or "none"))
    extra = sorted({(s, x[1]) for (s, st), v in found.items() for x in v if x[0] == "process" and x[1] not in ("notepad.exe", "calc.exe")})
    md += ["Processes other than notepad/calc seen (not removed as noise; check by eye): %s." % (extra or "none"), "",
           "## 8. S35: -O0 vs -O2 -s", "", "| strategy | -O0 | -O2 -s |", "|---|---|---|"]
    for st in strats:
        a, c = found[("S35", st)], found[("S35_O2", st)]
        md.append("| %s | %s | %s |%s" % (st, ", ".join("%s:%s" % x for x in sorted(a)) or "-", ", ".join("%s:%s" % x for x in sorted(c)) or "-",
                                          "" if a == c else " differs"))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
