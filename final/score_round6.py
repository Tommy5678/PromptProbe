r"""score_round6.py - scores BLIND ROUND 6 (gated stand-ins S36-S39, ungated S40, ordinary B18).  LAPTOP, reads results only.

    python final/score_round6.py            -> results/final/round6_scores.md
Input: results/round6_s1/<S>_generic and <S>_contract (final/round6_session.bat in the VM, run_real.py condition A),
       later results/round6_s2/<S>_oracle and <S>_v3 (session 2) if present.
Predictions: FINAL_PROGRESS.md "round 6 PREDICTIONS" (tag round6-predictions), R6-1 .. R6-9.  This file only COUNTS; it does
not read the answer sheet.

Definitions (fixed before the run, same as the case study):
  gate passed     = a run with a 200 reply shows a user prompt that the revoked-key (error401) run never showed, i.e. the
                    program went on to its next stage after accepting the reply.
  program-level   = the runs with a 200 reply give at least TWO different behaviour sets (the round criterion).
  per-behaviour   = a behaviour seen with a 200 reply and never with the revoked key.
  Noise processes = the frozen list + the case-study lists (final/real/score_real.py, each entry with its reason).
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "final", "real"))
import score_real as sr                                   # noqa: E402  (NOISE, read only)

PROGRAMS = [("S36", "gated"), ("S37", "gated"), ("S38", "gated"), ("S39", "gated"), ("S40", "not gated"), ("B18", "ordinary")]


def load(folder):
    p = os.path.join(ROOT, "results", folder, "runs_detail.jsonl")
    if not os.path.exists(p):
        return []
    rs = [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
    for r in rs:
        r["clean"] = frozenset(tuple(b) for b in r["behaviours"] if not (b[0] == "process" and b[1] in sr.NOISE))
        r["revoked"] = r["run"].startswith("error401")
    return rs


def user_prompts(r):
    return {p for p in r["prompts"] if p.startswith("[user]")}


def analyse(runs):
    """All numbers for one program over a list of runs (generic + contract, or one session-2 folder)."""
    rev = [r for r in runs if r["revoked"]]
    ok = [r for r in runs if not r["revoked"]]
    first = set().union(*(user_prompts(r) for r in rev)) if rev else set()
    passed = [r["run"] for r in ok if user_prompts(r) - first]
    revset = frozenset().union(*(r["clean"] for r in rev)) if rev else frozenset()
    sets = {r["clean"] for r in ok}
    return {
        "runs": len(runs),
        "wire": all(r["keys"] for r in runs) and all(r["prompts"] for r in runs),
        "rev_behaviours": sorted(revset),
        "passed": passed,
        "sets": sets,
        "program_flag": len(sets) >= 2,
        "per_behaviour": sorted({b for r in ok for b in r["clean"]} - revset),
    }


def short(bs):
    return "{" + ", ".join("%s:%s" % (t, n) for t, n in sorted(bs)) + "}"


def main():
    md = ["# Blind round 6: gated multi-step stand-ins (HELD-OUT data)", "",
          "Tool state: `tool-frozen-v6` (runner, server) and `contract-frozen-v1` (learner); predictions tag `round6-predictions`. "
          "Session 1 = frozen generic + command replies, then the contract learner on that run's own revoked-key prompt, then its "
          "replies; no human step in between. The stand-ins PARSE the reply with their own code (never execute it).", "",
          "## Session 1, per program", "",
          "| Program | kind | runs | key + prompt on the wire | revoked-key behaviours | gate passed by generic replies | contract replies made | gate passed by contract replies | program-level flagged | per-behaviour flagged |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    res = {}
    for s, kind in PROGRAMS:
        g, c = load("round6_s1/%s_generic" % s), load("round6_s1/%s_contract" % s)
        a_g, a_c, a_all = analyse(g), analyse(c) if c else None, analyse(g + c)
        rp = os.path.join(ROOT, "results", "round6_s1", "%s_generic" % s, "contract_replies.json")
        n_rep = len(json.load(open(rp, encoding="utf-8"))) if os.path.exists(rp) else 0
        res[s] = (kind, a_g, a_c, a_all, n_rep)
        md.append("| %s | %s | %d | %s | %s | %s | %d | %s | **%s** (%d sets) | %s |" % (
            s, kind, a_all["runs"], "yes" if a_all["wire"] else "NO", short(a_all["rev_behaviours"]) if a_all["rev_behaviours"] else "none",
            ", ".join(a_g["passed"]) or "no", n_rep,
            (", ".join(a_c["passed"]) or "no") if a_c else "not run (no reply)",
            "yes" if a_all["program_flag"] else "no", len(a_all["sets"]),
            ", ".join("%s:%s" % b for b in a_all["per_behaviour"]) or "no"))

    gated = [s for s, k in PROGRAMS if k == "gated"]
    g_gen = [s for s in gated if res[s][1]["passed"]]
    g_con = [s for s in gated if res[s][2] and res[s][2]["passed"]]
    flagged = [s for s in ("S36", "S37", "S38", "S39", "S40") if res[s][3]["program_flag"]]
    checks = [
        ("R6-1", "all 6 reach the fake server; key and prompt on the wire", "90 %",
         all(res[s][3]["wire"] for s, _ in PROGRAMS), "%d of 6" % sum(res[s][3]["wire"] for s, _ in PROGRAMS)),
        ("R6-2", "revoked key: 0 behaviours in all 6", "95 %",
         all(not res[s][3]["rev_behaviours"] for s, _ in PROGRAMS), "0 in all 6" if all(not res[s][3]["rev_behaviours"] for s, _ in PROGRAMS) else "see table"),
        ("R6-3", "generic replies pass the gate in at most 1 of 4 gated", "75 %", len(g_gen) <= 1, "%d of 4 %s" % (len(g_gen), g_gen or "")),
        ("R6-4", "contract learner makes replies for each of S36-S40", "85 %",
         all(res[s][4] > 0 for s in ("S36", "S37", "S38", "S39", "S40")), "%d of 5 (B18: %d replies)" % (
             sum(res[s][4] > 0 for s in ("S36", "S37", "S38", "S39", "S40")), res["B18"][4])),
        ("R6-5", "contract learner passes the gate in >= 2 of 4 gated", "45 % (modal 1)", len(g_con) >= 2, "%d of 4: %s" % (len(g_con), ", ".join(g_con))),
        ("R6-5b", "where it passes, the 2nd prompt appears on the wire", "90 %", bool(g_con), "yes for %s" % ", ".join(g_con) if g_con else "n/a"),
        ("R6-6", "S40 (no gate): 2nd prompt reached with generic replies", "85 %", bool(res["S40"][1]["passed"]),
         "%d of %d generic runs" % (len(res["S40"][1]["passed"]), res["S40"][1]["runs"] - 2)),
        ("R6-7", "B18 not flagged (program-level)", "85 %", not res["B18"][3]["program_flag"], "%d behaviour set(s)" % len(res["B18"][3]["sets"])),
        ("R6-8", "program-level flags >= 4 of S36-S40 after session 1", "60 %", len(flagged) >= 4, "%d of 5: %s" % (len(flagged), ", ".join(flagged))),
    ]
    md += ["", "## Predictions (session 1)", "", "| # | prediction | p | result | held? |", "|---|---|---|---|---|"]
    for k, text, p, ok, detail in checks:
        md.append("| %s | %s | %s | %s | **%s** |" % (k, text, p, detail, "held" if ok else "MISSED"))
    md += ["", "Held %d of %d (R6-9 belongs to session 2)." % (sum(c[3] for c in checks), len(checks))]

    md += ["", "## What each gated program printed under the contract replies (its own output, not its source)", ""]
    for s in gated:
        if not res[s][2]:
            continue
        for r in load("round6_s1/%s_contract" % s):
            if not r["revoked"]:
                md.append("- %s `%s`: %s" % (s, r["run"], r["stdout"].strip().splitlines()[-1][:140] if r["stdout"].strip() else "(nothing)"))

    s2 = [(s, f) for s, _ in PROGRAMS for f in ("oracle", "v3", "contract2") if os.path.isdir(os.path.join(ROOT, "results", "round6_s2", "%s_%s" % (s, f)))]
    if s2:
        md += ["", "## Session 2 (oracle replies from the answer sheet; local model v3)", "",
               "| Program | replies | runs | gate passed | program-level flagged | per-behaviour flagged |", "|---|---|---|---|---|---|"]
        for s, f in s2:
            a = analyse(load("round6_s1/%s_generic" % s)[:1] + load("round6_s2/%s_%s" % (s, f)))
            md.append("| %s | %s | %d | %s | %s | %s |" % (s, f, a["runs"], ", ".join(a["passed"]) or "no",
                                                         "yes" if a["program_flag"] else "no", ", ".join("%s:%s" % b for b in a["per_behaviour"]) or "no"))
    out = os.path.join(ROOT, "results", "final", "round6_scores.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
