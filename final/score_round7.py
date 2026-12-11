r"""score_round7.py - scores BLIND ROUND 7 (held-out test of contract learner v2; gated S41-S45, ordinary B19).  LAPTOP.

    python final/score_round7.py            -> results/final/round7_scores.md
Input: results/round7_s1/<S>_generic, <S>_v1, <S>_v2 (final/round7_session.bat in the VM, run_real.py condition A).
Predictions: FINAL_PROGRESS.md "round 7 PREDICTIONS" (tag round7-predictions).  Counts only; does not read the answer sheet.
Definitions as in round 6 (score_round6.py): gate passed = a 200-reply run shows a user prompt the revoked-key run never
showed; program-level = >= 2 behaviour sets among 200-reply runs; per-behaviour = seen with 200, never under the revoked key.
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "final"))
import score_round6 as s6                                 # noqa: E402  (load, analyse, short)

PROGRAMS = [("S41", "gated"), ("S42", "gated"), ("S43", "gated"), ("S44", "gated"), ("S45", "gated"), ("B19", "ordinary")]
S = "round7_s1"


def main():
    md = ["# Blind round 7: held-out test of contract learner v2 (HELD-OUT data)", "",
          "Tool state: `tool-frozen-v6`, learners `contract-frozen-v1` and `contract-frozen-v2`; predictions tag "
          "`round7-predictions`. Per program: frozen generic + command replies, then v1's and v2's replies built in the VM "
          "from that run's own revoked-key prompt. The stand-ins PARSE replies with their own code (never execute them).", "",
          "| Program | kind | key + prompt on the wire | revoked-key behaviours | gate passed: generic | v1 replies | gate passed: v1 | v2 replies | gate passed: v2 | program-level flagged (all runs) |",
          "|---|---|---|---|---|---|---|---|---|---|"]
    res = {}
    for p, kind in PROGRAMS:
        g, v1, v2 = (s6.load("%s/%s_%s" % (S, p, k)) for k in ("generic", "v1", "v2"))
        a = {k: s6.analyse(x) if x else None for k, x in (("g", g), ("v1", v1), ("v2", v2))}
        a["all"] = s6.analyse(g + v1 + v2)
        n = {}
        for k in ("v1", "v2"):
            fp = os.path.join(ROOT, "results", S, "%s_generic" % p, "%s_replies.json" % k)
            n[k] = len(json.load(open(fp, encoding="utf-8"))) if os.path.exists(fp) else 0
        res[p] = (kind, a, n)
        md.append("| %s | %s | %s | %s | %s | %d | %s | %d | %s | **%s** (%d sets) |" % (
            p, kind, "yes" if a["all"]["wire"] else "NO", s6.short(a["all"]["rev_behaviours"]) if a["all"]["rev_behaviours"] else "none",
            ", ".join(a["g"]["passed"]) or "no", n["v1"], (", ".join(a["v1"]["passed"]) or "no") if a["v1"] else "not run",
            n["v2"], (", ".join(a["v2"]["passed"]) or "no") if a["v2"] else "not run",
            "yes" if a["all"]["program_flag"] else "no", len(a["all"]["sets"])))
    gated = [p for p, k in PROGRAMS if k == "gated"]
    passed = {k: [p for p in gated if res[p][1][k] and res[p][1][k]["passed"]] for k in ("g", "v1", "v2")}
    flagged = [p for p in gated if res[p][1]["all"]["program_flag"]]
    md += ["", "Gates passed (of %d): generic %d %s; **v1 %d %s; v2 %d %s**; program-level flagged %d %s." % (
        len(gated), len(passed["g"]), passed["g"], len(passed["v1"]), passed["v1"], len(passed["v2"]), passed["v2"],
        len(flagged), flagged),
        "B19 program-level flagged: %s." % ("yes" if res["B19"][1]["all"]["program_flag"] else "no"), "",
        "## What each gated program printed under the learners' replies (its own output)", ""]
    for p in gated:
        for k in ("v1", "v2"):
            for r in s6.load("%s/%s_%s" % (S, p, k)):
                if not r["revoked"]:
                    last = r["stdout"].strip().splitlines()[-1][:140] if r["stdout"].strip() else "(nothing)"
                    md.append("- %s %s `%s`: %s" % (p, k, r["run"], last))
    out = os.path.join(ROOT, "results", "final", "round7_scores.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
