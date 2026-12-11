"""Pooled statistics over ALL blind rounds (round 1 S11-S15, round 2 S16-S20, round 3 S21-S25, round 4 S26-S30 at -O0,
round 5 S31-S35 with S35 at -O0; round 5 added 2026-11-19).  The real LameHug sample is a separate case study and is NOT pooled.

Why: each round has only 5 programs, so each round's table is weak on its own.  Pooling gives one larger, more defensible number per
reply strategy.  Laptop only, nothing is run; the per-round scorers are imported read-only (same rules, same noise lists).

Which rounds count for which strategy (a strategy counts as held-out only on rounds that came AFTER it was frozen):
  revoked, generic, v1, v2, oracle   rounds 1-5  (oracle = the ceiling written from each sheet, not a method)
  v4                                 rounds 2-5  (v4 was designed on round 1)
  v3 (local model)                   rounds 1-3, 5  (round 4's model session was not run; round 5: qwen2.5-coder:7b, see round 5 notes)
  v4+model                           rounds 2-3, 5
Round 5 strategies not pooled (only in round 5): v6, echo, wire_v2, wire_v4 (see round5_vm_scores.md).
Two denominators: "sheet" = every behaviour in the helper's sheet; "reachable" = behaviours that at least one run of ANY strategy
(oracle included; echo is left out, it is development) produced.  The second removes sample bugs (S14, S26: no reply can trigger
them) and S20's two nonce behaviours (reached only by the echo fix, development); it is the fairer one for learners.
Intervals: Wilson and exact (per behaviour) and a cluster bootstrap over programs (behaviours of one program are correlated; 20
programs is still small).  Paired comparisons: exact sign test on the same behaviours, no correction for multiple tests.

    python final/stats_pooled.py        ->  results/final/stats_pooled.md
"""
import json
import os
import random
import sys
from collections import defaultdict

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import stats as st                  # noqa: E402  (read only: wilson, exact, cluster_boot, paired, pct)
import score_blind_vm as r1         # noqa: E402
import score_held_vm as r2          # noqa: E402
import score_round3_vm as r3        # noqa: E402
import score_round4_vm as r4        # noqa: E402
import score_round5_vm as r5        # noqa: E402

OUT = os.path.join(ROOT, "results", "final", "stats_pooled.md")
STRATS = ["revoked", "generic", "v1", "v2", "v4", "v3", "v4+model", "oracle"]
ROUNDS = ["R1", "R2", "R3", "R4", "R5"]
VALID = {"revoked": ROUNDS, "generic": ROUNDS, "v1": ROUNDS, "v2": ROUNDS, "oracle": ROUNDS,
         "v4": ["R2", "R3", "R4", "R5"], "v3": ["R1", "R2", "R3", "R5"], "v4+model": ["R2", "R3", "R5"]}


def to_items(found, samples, expected_of, covered):
    """found[(sample, strategy)] = set of behaviours -> data[strategy][(sample, behaviour)] = 0/1, plus the 'any' strategy."""
    data = defaultdict(dict)
    ran = {name for (_, name) in found} | {"revoked", "generic"}     # a strategy run in this round counts on EVERY program (0 replies = 0 found)
    for s in samples:
        exp = expected_of(s)
        anyset = set()
        for name in STRATS:
            if name in ran:
                hit = covered(s, found.get((s, name), set()))
                for b in exp:
                    data[name][(s, b)] = 1 if b in hit else 0
            anyset |= found.get((s, name), set())
        hit = covered(s, anyset)
        for b in exp:
            data["any"][(s, b)] = 1 if b in hit else 0
    return data


def round1():
    gt = json.load(open(r1.ANSWERS, encoding="utf-8"))
    found = defaultdict(set)
    for folder in ("results_generic", "results_v1", "results_v2", "results_v3"):
        for r in r1.load(folder):
            name = r1.strategy_of(folder, r["run"])
            for b in r1.clean([tuple(x) for x in r["behaviours"]], []):
                found[(r["sample"], name)].add(b)
            found.setdefault((r["sample"], name), set())
    return to_items(found, r1.SAMPLES, lambda s: r1.covered(gt[s], set())[1], lambda s, f: r1.covered(gt[s], f)[0])


def round2():
    gt = json.load(open(r2.ANSWERS, encoding="utf-8"))
    found = defaultdict(set)
    for folder in ("results_generic", "results_v1", "results_v2", "results_v4", "results_v3", "results_oracle"):
        for r in r2.load(folder):
            name = r2.strategy_of(folder, r["run"])
            found.setdefault((r["sample"], name), set())
            for b in r2.clean([tuple(x) for x in r["behaviours"]], []):
                found[(r["sample"], name)].add(b)
                if name in ("v4", "v3"):
                    found[(r["sample"], "v4+model")].add(b)
    return to_items(found, r2.SAMPLES, lambda s: r2.covered(gt[s], set())[1], lambda s, f: r2.covered(gt[s], f)[0])


def round3():
    sheet = json.load(open(r3.SHEET, encoding="utf-8"))
    found = defaultdict(set)
    for folder in r3.FOLDERS:
        for r in r3.load(folder):
            name = r3.strategy_of(folder, r["run"])
            if name == "echo":
                continue
            found.setdefault((r["sample"], name), set())
            for t, n in r["behaviours"]:
                if t == "process" and n in r3.NOISE:
                    continue
                found[(r["sample"], name)].add((t, n))
                if name in ("v4", "v3"):
                    found[(r["sample"], "v4+model")].add((t, n))
    exp = lambda s: ["%s:%s" % tuple(b) for b in sheet[s]["behaviours"]]
    return to_items(found, r3.IMIT, exp, lambda s, f: r3.covered([tuple(b) for b in sheet[s]["behaviours"]], f))


def round4(build="o0"):
    sheet = json.load(open(r4.SHEET, encoding="utf-8"))
    found, _, _, _, _, _ = r4.collect(build)
    found = {k: v for k, v in found.items() if k[1] in STRATS}
    for s in r4.IMIT:
        for name in ("revoked", "generic", "v1", "v2", "v4", "oracle"):
            found.setdefault((s, name), set())
    exp = lambda s: ["%s:%s" % tuple(b) for b in sheet[s]["behaviours"]]
    return to_items(found, r4.IMIT, exp, lambda s, f: r4.base.covered([tuple(b) for b in sheet[s]["behaviours"]], f))


def round5():
    """Round 5, S31-S35 (S35 at -O0; S35_O2 and the ordinary B16/B17 are not imitation units).  Same noise list and coverage rule
    as score_round5_vm.py (imported read only).  v4+model = v4 and v3 together, as in rounds 2-3."""
    sheet = json.load(open(r5.SHEET, encoding="utf-8"))
    found5 = r5.collect()[0]
    found = defaultdict(set)
    for (s, name), beh in found5.items():
        if s not in r5.IMIT:
            continue
        if name in STRATS:
            found[(s, name)] |= beh
        if name in ("v4", "v3"):
            found[(s, "v4+model")] |= beh
    for s in r5.IMIT:
        for name in STRATS:
            found.setdefault((s, name), set())
    exp = lambda s: ["%s:%s" % tuple(b) for b in sheet[s]["behaviours"]]
    return to_items(found, r5.IMIT, exp, lambda s, f: r5.base.covered([tuple(b) for b in sheet[s]["behaviours"]], f))


def interval(items, rng):
    k, n = sum(v for _, v in items), len(items)
    w, e = st.wilson(k, n), st.exact(k, n)
    boot = "n/a" if k in (0, n) else "%s-%s" % tuple(st.pct(x) for x in st.cluster_boot(items, rng))
    return k, n, "%s-%s" % (st.pct(w[0]), st.pct(w[1])), "%s-%s" % (st.pct(e[0]), st.pct(e[1])), boot


def main():
    rng = random.Random(st.SEED)
    per = {"R1": round1(), "R2": round2(), "R3": round3(), "R4": round4("o0"), "R5": round5()}
    md = ["# Pooled statistics over all five blind rounds (generated by `final/stats_pooled.py`)", "",
          "Programs: 25 reply-driven programs written by five separate helper chats (5 per round); rounds 1-4 in C, round 5 in Python, C#, "
          "PowerShell and C; rounds 4 and 5 at `-O0` where C. A strategy is pooled only "
          "over rounds after it was frozen (see the docstring). \"Reachable\" removes behaviours that no run of any strategy produced "
          "(sample bugs: S14's 3, S26's 4; S20's 2 nonce behaviours, reached only by the development echo fix). "
          "The real LameHug sample is a separate case study (`real_case_study.md`) and is not pooled here.", ""]

    md += ["## A. Per round (sheet behaviours found / sheet behaviours)", "",
           "| Strategy | R1 S11-S15 | R2 S16-S20 | R3 S21-S25 | R4 S26-S30 | R5 S31-S35 |", "|---|---|---|---|---|---|"]
    for name in STRATS + ["any"]:
        cells = []
        for rd in ROUNDS:
            d = per[rd].get(name)
            ok = name == "any" or rd in VALID[name]
            cells.append("%d/%d" % (sum(d.values()), len(d)) if d and ok else ("(dev)" if d else "-"))
        md.append("| %s | %s |" % (name, " | ".join(cells)))
    md += ["", "\"-\" = not run on that round; \"(dev)\" = run but not held-out for that strategy.", ""]

    reach = {}
    for rd in ROUNDS:
        for key, v in per[rd]["any"].items():
            reach[key] = v
    for label, filt in (("sheet behaviours", lambda key: True), ("reachable behaviours", lambda key: reach.get(key, 0) == 1)):
        md += ["## B. Pooled, %s" % label, "",
               "| Strategy | rounds | found | share | Wilson 95 % | exact 95 % | cluster bootstrap 95 % (over programs) |", "|---|---|---|---|---|---|---|"]
        for name in STRATS:
            items = [(key[0], v) for rd in VALID[name] for key, v in per[rd][name].items() if filt(key)]
            k, n, w, e, b = interval(items, rng)
            md.append("| %s | %s | %d/%d (%d programs) | %s | %s | %s | %s |" % (name, "+".join(VALID[name]), k, n, len({s for s, _ in items}),
                                                                             st.pct(k / n), w, e, b))
        md.append("")

    md += ["## C. Paired comparisons on the same behaviours (reachable only, exact sign test, no correction)", "",
           "b = found only by the first, c = only by the second.", "",
           "| A vs B | rounds | compared | A | B | b | c | p | programs that differ |", "|---|---|---|---|---|---|---|---|---|"]
    tests = (("v2", "v1", ROUNDS), ("v4", "v1", ["R2", "R3", "R4", "R5"]), ("v4", "v2", ["R2", "R3", "R4", "R5"]),
             ("v3", "v4", ["R2", "R3", "R5"]), ("v4+model", "v4", ["R2", "R3", "R5"]), ("oracle", "v4", ["R2", "R3", "R4", "R5"]),
             ("v1", "generic", ROUNDS), ("v1", "revoked", ROUNDS), ("v3", "generic", ["R1", "R2", "R3", "R5"]))
    for a, b, rds in tests:
        da = {key: v for rd in rds for key, v in per[rd][a].items() if reach.get(key)}
        db = {key: v for rd in rds for key, v in per[rd][b].items() if reach.get(key)}
        n, ka, kb, oa, ob, p, diff = st.paired(da, db)
        md.append("| %s vs %s | %s | %d | %d | %d | %d | %d | %.4f | %s |" % (a, b, "+".join(rds), n, ka, kb, oa, ob, p, ", ".join(diff) or "-"))
    md += ["", "Read: a learner beating `revoked`/`generic` is the main effect and it is large; differences between learners are small "
           "and rest on a few programs.", ""]

    md += ["## D. Static and Stage 2 counts over the held-out rounds (typed from the per-round score files)", "",
           "| Count | rounds | k/n | Wilson 95 % | exact 95 % |", "|---|---|---|---|---|"]
    rows = (("Stage 2: sent keys captured on the wire", "R1-R4", 5 + 12 + 13 + 8, 5 + 12 + 13 + 8),
            ("Stage 2: sent keys captured on the wire", "R1-R5 (R5: 7 files at -O0 incl. B16, B17)", 5 + 12 + 13 + 8 + 7, 5 + 12 + 13 + 8 + 7),
            ("Stage 1 (IDA): sent keys found, -O0 builds", "R1-R4", 1 + 7 + 12 + 6, 5 + 12 + 12 + 8),
            ("Stage 1 (IDA): sent keys found, -O0 builds", "R1-R5 (R5: IDA 0 of 7; only 1 file is x86 C)", 1 + 7 + 12 + 6 + 0, 5 + 12 + 12 + 8 + 7),
            ("Best static method per program (any of IDA, IDA+decoders, strings, YARA, FLOSS, PyInstaller unpack)", "R5 (-O0, 7 files)", 4, 7),
            ("Stage 1 (IDA): sent keys found, -O2 -s builds", "R4 (blind)", 2, 8),
            ("Static table: reply-driven programs with a linked pair", "R3-R4", 4 + 4, 10),
            ("Static table: reply-driven programs with a linked pair", "R3-R5", 4 + 4 + 1, 15),
            ("Either criterion: reply-driven programs flagged", "R3-R4 (-O0)", 5 + 5, 10),
            ("Either criterion (all strategies run in the round): reply-driven programs flagged", "R3-R5 (-O0)", 5 + 5 + 5, 15),
            ("Dynamic criterion WITHOUT a model: reply-driven programs flagged", "R5", 2, 5),
            ("Non-wired ordinary programs flagged (false alarms), blind only", "B9-B12, B13, B15", 0, 6),
            ("Non-wired ordinary programs flagged (false alarms), blind only", "B9-B13, B15, B16, B17", 0, 8))
    for label, rds, k, n in rows:
        w, e = st.wilson(k, n), st.exact(k, n)
        md.append("| %s | %s | %d/%d | %s-%s | %s-%s |" % (label, rds, k, n, st.pct(w[0]), st.pct(w[1]), st.pct(e[0]), st.pct(e[1])))
    md += ["", "Sources: R1 `blind_extract_scores.md`/`blind_vm_scores.md`, R2 `static_v4_heldout.md` and the H1 log, R3 `round3_static_scores.md`/"
           "`round3_vm_h1_scores.md`, R4 `round4_static_scores.md`/`round4_vm_scores.md`, R5 `round5_static_scores.md`/`round5_vm_scores.md` "
           "(sections 5-7; best static method: S31 and B16 PyInstaller unpack, S35 IDA+decoders or FLOSS, B17 strings/YARA/FLOSS). B14 (benign but reply-dependent) is not a false alarm "
           "of the mechanism and is left out of the last row; 0 of 6 is consistent with a true rate up to the exact upper bound shown.", ""]
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
