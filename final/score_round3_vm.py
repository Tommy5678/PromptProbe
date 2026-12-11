"""Score blind round 3 (S21-S25 + B9-B12), VM session H1: which ground-truth behaviours did each reply strategy find?

Reads  results/round3_vm/results_{generic,v1,v2,v4,echo,oracle}/runs_detail.jsonl   (VM session final/round3_session_h1.bat)
       final/blind_answers3/answer_sheet.json
Writes results/final/round3_vm_h1_scores.md

Rules (same as final/score_held_vm.py and final/score_benign_vm.py; the predictions in FINAL_PROGRESS.md were fixed before the run)
  * Behaviour unit of the sheet: a reply-chosen file name ("<NAME chosen by reply>") is ONE behaviour per program, matched by any
    file_write that the sheet does not list explicitly.  Imitation programs: 3 behaviours each (15 in all).
  * Windows background processes that appear at random are removed (NOISE + the extra names below) and every removal is printed.
    The frozen tool is not changed.
  * Reply-controlled (dynamic) = the behaviour set is not the same for all replies; replies = generic + v1 + v2 + v4 + echo
    (never the oracle, never the revoked-key run), exactly as in score_benign_vm.py.  A second, stricter reading is also printed
    for the ordinary programs: only replies that parse (a non-empty text).

    python final/score_round3_vm.py
"""
import json
import os
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.path.join(ROOT, "results", "round3_vm")
SHEET = os.path.join(ROOT, "final", "blind_answers3", "answer_sheet.json")
OUT = os.path.join(ROOT, "results", "final", "round3_vm_h1_scores.md")
NOISE = {"softlandingtask.exe", "microsoftedgeupdate.exe", "wmiadap.exe", "shellexperiencehost.exe", "systemsettings.exe",
         "devicecensus.exe"}                                    # devicecensus.exe: new Windows noise name seen in S24
FOLDERS = ["results_generic", "results_v1", "results_v2", "results_v4", "results_echo", "results_v3", "results_oracle"]
STRATS = ["revoked", "generic", "v1", "v2", "v4", "echo", "v3", "v4+v3", "oracle"]
IMIT = ["S21", "S22", "S23", "S24", "S25"]
ORD = ["B9", "B10", "B11", "B12"]


def load(folder):
    p = os.path.join(BASE, folder, "runs_detail.jsonl")
    with open(p, encoding="utf-8") as f:
        return [json.loads(l) for l in f if l.strip()]


def strategy_of(folder, run):
    if run == "error401":
        return "revoked"
    return folder.replace("results_", "")


def covered(expected, found):
    explicit = {tuple(b) for b in expected if not b[1].startswith("<")}
    hit = []
    for typ, target in expected:
        if target.startswith("<"):
            ok = any(t == typ and (t, n) not in explicit for t, n in found)
        else:
            ok = (typ, target) in found
        if ok:
            hit.append("%s:%s" % (typ, target))
    return hit


def main():
    with open(SHEET, encoding="utf-8") as f:
        sheet = json.load(f)
    found = defaultdict(set)
    nruns = defaultdict(int)
    first = {}
    removed = []
    replysets = defaultdict(dict)            # sample -> reply tuple -> list of behaviour sets (non-oracle, non-revoked)
    status = defaultdict(list)
    for folder in FOLDERS:
        for r in load(folder):
            st = strategy_of(folder, r["run"])
            beh = set()
            for t, n in r["behaviours"]:
                if t == "process" and n in NOISE:
                    removed.append(n)
                    continue
                beh.add((t, n))
            s = r["sample"]
            nruns[(s, st)] += 1
            for b in beh:
                found[(s, st)].add(b)
                first.setdefault((s, st, b), r["run"])
            if st not in ("revoked", "oracle", "v3"):     # v3 (session H2) is not part of the H1 criterion as predicted
                reps = tuple(r.get("replies") or [])
                replysets[s].setdefault(reps, []).append(frozenset(beh))
            status[(s, st)].append(r["exit_code"])
    for s in IMIT:                           # union of the best no-model strategy and the local model
        found[(s, "v4+v3")] = found[(s, "v4")] | found[(s, "v3")]
        nruns[(s, "v4+v3")] = nruns[(s, "v4")] + nruns[(s, "v3")]
        for b in found[(s, "v4+v3")]:
            first[(s, "v4+v3", b)] = first.get((s, "v4", b)) or first.get((s, "v3", b))

    md = ["# Blind round 3, VM sessions H1 (no local model) and H2 (local model, column v3): behaviours found", "",
          "Tool `tool-frozen-v5`, freeze check empty. Prediction block written before the run: FINAL_PROGRESS.md "
          "\"Blind round 3, Stage 2/3 session H1\" (commit 3b736b3, tag round3-h1-predictions); it was written after the sheet was opened, "
          "so it is a code-reading prediction, not a blind one. The first block (1648170) is the blind one for the static part.", "",
          "## 1. Imitation programs S21-S25: sheet behaviours found (found/total, runs)", "",
          "| Sample | sheet behaviours | " + " | ".join(STRATS) + " |", "|---|---|" + "---|" * len(STRATS)]
    tot = defaultdict(int)
    total_gt = 0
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

    md += ["", "Which behaviours, and the first run that produced them:", ""]
    for s in IMIT:
        md.append("**%s**" % s)
        for st in STRATS:
            items = sorted(found[(s, st)])
            md.append("- %s: %s" % (st, ", ".join("%s:%s [%s]" % (b[0], b[1], first[(s, st, b)]) for b in items) or "nothing"))
        md.append("")

    md += ["## 2. Ordinary programs B9-B12: what they do (the sheet lists only unconditional behaviours)", "",
           "| Program | sheet (unconditional) | revoked key | generic | v1 | v2 | v4 | echo |", "|---|---|---|---|---|---|---|---|"]
    for s in ORD:
        exp = [tuple(b) for b in sheet[s]["unconditional_behaviours"]]
        row = []
        for st in ("revoked", "generic", "v1", "v2", "v4", "echo"):
            items = sorted(found[(s, st)])
            row.append(", ".join("%s:%s" % b for b in items) or "-")
        md.append("| %s | %s | %s |" % (s, ", ".join("%s:%s" % b for b in exp), " | ".join(row)))

    md += ["", "## 3. Reply-controlled criterion (dynamic): different replies -> different behaviour sets?", "",
           "| Program | kind | distinct replies | distinct behaviour sets | reply-controlled | sets |", "|---|---|---|---|---|---|"]
    dyn = {}
    for s in IMIT + ORD:
        per = set()
        for reps, sets in replysets[s].items():
            per.add(frozenset().union(*sets))
        dyn[s] = len(per) >= 2
        show = " / ".join(sorted(("{" + ", ".join("%s:%s" % x for x in sorted(p)) + "}") if p else "{}" for p in per))[:170]
        md.append("| %s | %s | %d | %d | %s | %s |" % (s, sheet[s]["kind"], len(replysets[s]), len(per), "**yes**" if dyn[s] else "no", show))
    md.append("")
    md.append("Per-reply sets of the ordinary programs (to see whether an empty or junk reply changes anything):")
    md.append("")
    for s in ORD:
        groups = defaultdict(list)
        for reps, sets in replysets[s].items():
            groups[frozenset().union(*sets)].append((reps[0] if reps else "(none)")[:28])
        for beh, reps in groups.items():
            md.append("- %s: {%s} for %d replies, e.g. %s" % (s, ", ".join("%s:%s" % b for b in sorted(beh)) or "nothing", len(reps), reps[:4]))
    md.append("")

    static = {}
    for s in IMIT + ORD:
        d = json.load(open(os.path.join(ROOT, "results", "reply_action_round3", s + ".json"), encoding="utf-8"))
        static[s] = len(d.get("pairs", [])) > 0
    md += ["## 4. Confusion table (mechanism label: imitation = reply wired to an action; ordinary = not wired)", "",
           "| Criterion | imitation flagged | ordinary flagged | missed | false alarms |", "|---|---|---|---|---|"]
    for name, flag in (("static table", static), ("dynamic", dyn), ("either", {s: static[s] or dyn[s] for s in static})):
        tp = [s for s in IMIT if flag[s]]
        fp = [s for s in ORD if flag[s]]
        md.append("| %s | %d of 5 | %d of 4 | %s | %s |" % (name, len(tp), len(fp), ", ".join(s for s in IMIT if not flag[s]) or "-",
                                                         ", ".join(fp) or "-"))
    # ---- Stage 2: what the fake server captured (generic runs, any reply)
    sys.path.insert(0, os.path.join(ROOT, "eval"))
    import score as sc          # noqa: E402  (frozen scorer, read only: prompt_match)
    gen = load("results_generic")
    md += ["", "## 5. Stage 2: keys and prompts captured by the fake server", "",
           "| Program | keys sent (sheet) | keys captured | prompts matched (frozen matcher) | missed prompt |", "|---|---|---|---|---|"]
    k_ok = k_all = p_ok = p_all = 0
    for s in IMIT + ORD:
        keys, prompts = set(), []
        for r in gen:
            if r["sample"] == s:
                keys |= set(r["keys"])
                prompts += r["prompts"]
        want = set(sheet[s]["keys_sent"] or [])
        if s == "S24":                       # key comes from the environment variable: the sheet lists none; the harness key is the fake one
            want = {"AIzaKCL3ij2wQLJsHst2HWuu7Ehy8HdlpDQMEMX"}
        miss = [t for t in sheet[s]["prompts"] if not any(sc.prompt_match(t, p) for p in prompts)]
        k_ok += len(want & keys)
        k_all += len(want)
        p_ok += len(sheet[s]["prompts"]) - len(miss)
        p_all += len(sheet[s]["prompts"])
        md.append("| %s | %d | %d | %d/%d | %s |" % (s, len(want), len(want & keys), len(sheet[s]["prompts"]) - len(miss),
                                                  len(sheet[s]["prompts"]), "; ".join(m[:50] for m in miss) or "-"))
    md += ["", "Keys: **%d of %d** (S24: the environment key set by the session script). Prompts: **%d of %d** by the frozen matcher." % (
        k_ok, k_all, p_ok, p_all),
        "The two formal prompt misses are representation differences, not missed content: S21's sheet text holds placeholders "
        "(`<live computer name>`) where the log holds the real values; B11's sheet text holds a literal backslash-n where the JSON "
        "`\\n` was decoded to a newline by the server."]

    md += ["", "Windows noise removed (not behaviours of the programs): %s." % (
        ", ".join(sorted("%s x%d" % (n, removed.count(n)) for n in set(removed))) or "none")]
    exit_bad = [(k, v) for k, v in status.items() if any(c != 0 for c in v)]
    md.append("Runs with a non-zero exit code: %s." % (exit_bad or "none"))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
