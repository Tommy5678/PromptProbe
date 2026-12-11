r"""explore_nonempty.py - EXPLORATORY re-score of the program-level "reply-controlled" criterion.  LAPTOP, reads results only.

    python final/explore_nonempty.py        -> results/final/explore_nonempty.md

Why: round 7's ordinary B19 was a false alarm.  It saves every answer except an EMPTY one, so "empty vs any text" gave
two behaviour sets.  The refinement "compare only runs with a NON-EMPTY reply" was defined AFTER seeing B19
(FINAL_PROGRESS.md, 2026-11-21, committed before this script was run).  Everything here is EXPLORATORY, never held-out.

Rule (fixed in that entry):
  standard   : flagged if the runs with a non-revoked reply show >= 2 different behaviour sets
  non-empty  : the same, over runs whose reply text is non-empty in at least one request (whitespace stripped)
  never count: revoked-key runs (error401*), oracle / hand-written runs.  All other strategies of a program are pooled,
               so "standard" here is the pooled version and can differ from a round's per-strategy columns.
  behaviours : as recorded, minus the documented noise lists (frozen runner + final/real/score_real.py); digits
               normalised for PromptLock only, as in its scorer.
"""
import glob
import json
import os
import re
import sys
from collections import defaultdict

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")
sys.path.insert(0, os.path.join(ROOT, "final", "real"))
import score_real as sr                                   # noqa: E402  (NOISE = frozen list + documented additions)
sys.path.insert(0, os.path.join(ROOT, "final"))
import score_round5_vm as s5                              # noqa: E402  (round 3 + round 5 scorers' documented noise lists)
NOISE = set(sr.NOISE) | set(s5.NOISE)

# (group label, glob of result folders relative to results/, program id: "sample" field or a fixed name)
FROZEN = [  # frozen runner (vm/run_all.py): one folder per strategy, field "sample"
    ("B1-B8 (ours)", "benign_vm/results_*"),
    ("round 1 S11-S15", "blind_vm/results_*"),
    ("round 2 S16-S20", "heldout_vm/results_*"),
    ("round 3 S21-S25, B9-B12", "round3_vm/results_*"),
    ("round 4 -O0 S26-S30, B13-B15", "round4_o0_vm/results_*"),
    ("round 4 -O2 S26-S30, B13-B15", "round4_o2_vm/results_*"),
    ("round 5 S31-S35, B16-B17", "round5_s*_vm/results_*"),
]
REAL = [  # case-study runner (final/real/run_real.py): one program per folder group
    ("round 6", "round6_s1/{p}_*", ["S36", "S37", "S38", "S39", "S40", "B18"]),
    ("round 6 session 2", "round6_s2/{p}_*", ["S36", "S37", "S38", "S39", "S40", "B18"]),
    ("round 7", "round7_s1/{p}_*", ["S41", "S42", "S43", "S44", "S45", "B19"]),
    ("real benign tools", "real_ctrl/{p}", ["C1", "C2", "C3", "C3b", "C4", "C5", "C6", "C7", "C8", "C9"]),
]
REAL_SAMPLES = [  # hand-written replies (LameHug session 2 = real_dyn2) are oracle-like and never count
    ("LameHug 766c356d (sessions 1 + 3)", ["real_dyn", "real_dyn3"]),
    ("LameHug d6af1c9f (held-out variant)", ["real_ho1", "real_ho2"]),
    ("PromptLock e24fe0dd", ["real_pl_dyn"]),
]
EXCLUDE = ("oracle",)


def noise_free(behaviours, digits=False):
    out = set()
    for b in behaviours:
        t, n = b[0], b[1]
        if t == "process" and n in NOISE:
            continue
        out.add((t, re.sub(r"\d+", "#", n) if digits else n))
    return frozenset(out)


def nonempty_frozen(r):
    return any(isinstance(x, str) and x.strip() for x in (r.get("replies") or []))


def nonempty_real(r):
    texts = [q.get("reply_text") for q in r.get("requests") or [] if q.get("provider") not in (None, "http-sink", "huggingface-hub")]
    return any(isinstance(x, str) and x.strip() for x in texts)


def judge(runs):
    """runs: [(set, nonempty)] of non-revoked runs -> (standard sets, non-empty sets)."""
    return {s for s, _ in runs}, {s for s, ne in runs if ne}


def kind(p):
    if p in ("C3", "C3b"):
        return "reply-executing tool"
    if p.startswith("C"):
        return "ordinary tool"
    if p.startswith("B"):
        return "ordinary"
    return "imitation"


def main():
    rows = []
    for label, pat in FROZEN:
        progs = defaultdict(list)
        for d in sorted(glob.glob(os.path.join(RES, pat))):
            if any(x in os.path.basename(d) for x in EXCLUDE):
                continue
            p = os.path.join(d, "runs_detail.jsonl")
            if not os.path.exists(p):
                continue
            for line in open(p, encoding="utf-8"):
                r = json.loads(line)
                if r["run"].startswith("error401"):
                    continue
                progs[r["sample"]].append((noise_free(r["behaviours"]), nonempty_frozen(r)))
        for prog in sorted(progs):
            rows.append((label, prog, kind(prog)) + judge(progs[prog]))
    for label, pat, progs in REAL:
        for prog in progs:
            runs = []
            for d in sorted(glob.glob(os.path.join(RES, pat.format(p=prog)))):
                if any(x in os.path.basename(d) for x in EXCLUDE):
                    continue
                p = os.path.join(d, "runs_detail.jsonl")
                if not os.path.exists(p):
                    continue
                for line in open(p, encoding="utf-8"):
                    r = json.loads(line)
                    if not r["run"].startswith("error401"):
                        runs.append((noise_free(r["behaviours"]), nonempty_real(r)))
            if runs:
                rows.append((label, prog, kind(prog)) + judge(runs))
    for label, folders in REAL_SAMPLES:
        runs = []
        for f in folders:
            p = os.path.join(RES, f, "runs_detail.jsonl")
            for line in open(p, encoding="utf-8"):
                r = json.loads(line)
                if not r["run"].startswith("error401"):
                    runs.append((noise_free(r["behaviours"], digits="pl_" in f), nonempty_real(r)))
        rows.append((label, label.split()[0], "real malware") + judge(runs))

    md = ["# Exploratory: program-level criterion over NON-EMPTY replies only", "",
          "**Exploratory** (rule defined after round 7's B19 false alarm; definition committed before this ran). Standard = "
          "pooled over all non-revoked, non-oracle runs of a program; non-empty = the same over runs with a non-empty reply.", "",
          "| Group | Program | kind | standard: sets -> flag | non-empty: sets -> flag | changed? |", "|---|---|---|---|---|---|"]
    changed, tally = [], defaultdict(lambda: [0, 0, 0])
    for label, prog, k, std, ne in rows:
        fs, fn = len(std) >= 2, len(ne) >= 2
        if fs != fn:
            changed.append((label, prog, k, fs, fn))
        t = tally[k]
        t[0] += 1
        t[1] += fs
        t[2] += fn
        md.append("| %s | %s | %s | %d -> %s | %d -> %s | %s |" % (label, prog, k, len(std), "yes" if fs else "no",
                                                                  len(ne), "yes" if fn else "no", "**CHANGED**" if fs != fn else ""))
    md += ["", "## Summary", "", "| kind | programs | flagged (standard) | flagged (non-empty) |", "|---|---|---|---|"]
    for k in ("imitation", "real malware", "reply-executing tool", "ordinary", "ordinary tool"):
        if k in tally:
            md.append("| %s | %d | %d | %d |" % ((k,) + tuple(tally[k])))
    md += ["", "Programs whose flag changed: %d" % len(changed)]
    for label, prog, k, fs, fn in changed:
        md.append("- %s %s (%s): %s -> %s" % (label, prog, k, "flagged" if fs else "not flagged", "flagged" if fn else "not flagged"))
    out = os.path.join(RES, "final", "explore_nonempty.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
