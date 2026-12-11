"""Statistics for the final report (Phase 4, item 4): honest intervals and paired comparisons.  Laptop only, nothing is run.

Why: every headline number is a count out of a handful of behaviours (9 of 11, 19 of 23, 12 of 12).  A reviewer asks
"how sure are you?".  This script puts an interval on each count and tests the main comparisons, and says what the
intervals do NOT cover.  Inputs are the result files that already exist (no number is typed in, except the few key
counts that exist only as log entries; those are listed in TRANSCRIBED and marked as such in the output).

Method (kept simple on purpose):
  * Wilson 95 % interval and exact (Clopper-Pearson) 95 % interval for k out of n.
  * Cluster bootstrap over SAMPLES (resample the samples with replacement, 10 000 times).  Behaviours of one sample are
    not independent (one reply often triggers several), so the behaviour-level Wilson interval is too narrow; the
    bootstrap over samples is the more honest one.  With only 5 to 10 samples it is itself rough: read it as a warning
    about the size of the test set, not as a precise bound.
  * Paired comparison of two strategies on the SAME behaviours: count behaviours found only by A (b) and only by B (c),
    exact sign test (binomial) on b + c.  Behaviours of one sample are correlated, so the p-value is indicative only.
    No correction for the number of comparisons.
  * "Design set vs unseen samples": Fisher exact test of S1-S10 (built with the tool) against S11-S20 (not).
  * Coverage-vs-runs: the old band (10th-90th percentile) only shows which replies were drawn.  Here the band also
    resamples the samples (95 %), so it shows how much the curve depends on having just these 10 samples.

    python final/stats.py          ->  results/final/stats.md  and  results/final/stats_intervals.csv
"""
import csv
import json
import math
import os
import random
import sys
from collections import defaultdict

from scipy import stats as sps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "final"))
import coverage_curve as cc            # noqa: E402  (read-only: pools of replies and the hit rule)
import score_held_vm as sh             # noqa: E402  (read-only: held-out loading, noise list, hit rule)

OUT = os.path.join(ROOT, "results", "final")
BOOT = 10000
SEED = 6747
UNREACHABLE = {"S14"}                  # sample bug (see FINAL_PROGRESS.md), excluded everywhere as in behaviour_map.py

# Counts that exist only in FINAL_PROGRESS.md (tables of keys per method and the like).  (label, k, n, where)
TRANSCRIBED = [
    ("Stage 2 (fake server) sent keys, development S1-S15", 16, 16, "FINAL_PROGRESS.md, Phase 2 step 4, table A"),
    ("Stage 2 (fake server) sent keys, held-out S16-S20", 12, 12, "Phase 2 step 3b"),
    ("Stage 1 IDA sent keys, development S1-S15", 12, 16, "Phase 2 step 4, table A"),
    ("Stage 1 IDA sent keys, held-out S16-S20", 7, 12, "Phase 2 step 4, table A"),
    ("IDA + decoders sent keys, development (decoders tuned on S12-S15)", 16, 16, "Phase 2 step 4, table A"),
    ("IDA + decoders sent keys, held-out S16-S20", 8, 12, "Phase 2 step 4, table A"),
    ("strings + regex keys, development S1-S15", 10, 16, "Phase 2 step 4, table A"),
    ("strings + regex keys, held-out S16-S20", 11, 12, "Phase 2 step 4, table A"),
    ("local-model replies that trigger something, blind S11-S13", 88, 88, "Piece 3e"),
    ("helper-written samples (S11-S20) without a defect found by us (S14 unreachable, S17 safety)", 8, 10, "Piece 2, Safety review"),
]


# ---------------------------------------------------------------------------
# basic intervals
# ---------------------------------------------------------------------------
def wilson(k, n, z=1.959964):
    if n == 0:
        return (float("nan"), float("nan"))
    p = k / n
    d = 1 + z * z / n
    c = p + z * z / (2 * n)
    h = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n))
    return ((c - h) / d, (c + h) / d)


def exact(k, n, alpha=0.05):
    if n == 0:
        return (float("nan"), float("nan"))
    lo = 0.0 if k == 0 else sps.beta.ppf(alpha / 2, k, n - k + 1)
    hi = 1.0 if k == n else sps.beta.ppf(1 - alpha / 2, k + 1, n - k)
    return (float(lo), float(hi))


def cluster_boot(items, rng):
    """items = list of (sample, 0/1).  Resample samples with replacement; return the 2.5 / 97.5 percentile of found/total."""
    by = defaultdict(list)
    for s, v in items:
        by[s].append(v)
    samples = sorted(by)
    sums = {s: (sum(by[s]), len(by[s])) for s in samples}
    vals = []
    for _ in range(BOOT):
        k = n = 0
        for _ in samples:
            a, b = sums[rng.choice(samples)]
            k += a
            n += b
        vals.append(k / n)
    vals.sort()
    return vals[int(0.025 * BOOT)], vals[int(0.975 * BOOT) - 1]


def pct(x):
    return "%.0f %%" % (100 * x)


def interval_row(label, items, rng, extra=""):
    k, n = sum(v for _, v in items), len(items)
    ns = len({s for s, _ in items})
    w, e = wilson(k, n), exact(k, n)
    b = cluster_boot(items, rng)
    return {"label": label, "k": k, "n": n, "samples": ns, "wilson": w, "exact": e, "boot": b, "extra": extra}


# ---------------------------------------------------------------------------
# per-behaviour tables: data[dataset][strategy] = {(sample, behaviour): 0/1}
# ---------------------------------------------------------------------------
def from_behaviour_map():
    rows = list(csv.DictReader(open(os.path.join(OUT, "behaviour_map.csv"), encoding="utf-8")))
    strategies = ["revoked", "fixed", "hand", "v1", "v2", "v3"]
    dev, blind = defaultdict(dict), defaultdict(dict)
    for r in rows:
        s = r["sample"]
        if s in UNREACHABLE:
            continue
        target = dev if int(s[1:]) <= 10 else blind
        for st in strategies:
            if r[st] in ("found", "no"):                       # "notrun" = strategy was not run on this sample
                target[st][(s, r["behaviour"])] = 1 if r[st] == "found" else 0
    return dev, blind


def from_heldout():
    with open(sh.ANSWERS, encoding="utf-8") as f:
        gt = json.load(f)
    found = defaultdict(set)
    for folder in ("results_generic", "results_v1", "results_v2", "results_v4", "results_v3", "results_oracle"):
        for r in sh.load(folder):
            st = sh.strategy_of(folder, r["run"])
            for b in sh.clean([tuple(x) for x in r["behaviours"]], []):
                found[(r["sample"], st)].add(b)
                if st in ("v4", "v3"):
                    found[(r["sample"], "v4+model")].add(b)
    out = defaultdict(dict)
    for st in ("revoked", "generic", "v1", "v2", "v4", "v3", "v4+model", "oracle"):
        for s in sh.SAMPLES:
            hit, exp = sh.covered(gt[s], found[(s, st)])
            for b in exp:
                out[st][(s, b)] = 1 if b in hit else 0
    return out


# ---------------------------------------------------------------------------
def paired(a, b):
    """a, b: {(sample, behaviour): 0/1}.  Compare on the behaviours present in both."""
    common = sorted(set(a) & set(b))
    only_a = sum(1 for key in common if a[key] and not b[key])
    only_b = sum(1 for key in common if b[key] and not a[key])
    ka, kb = sum(a[key] for key in common), sum(b[key] for key in common)
    p = 1.0 if only_a + only_b == 0 else sps.binomtest(min(only_a, only_b), only_a + only_b, 0.5).pvalue
    diff_samples = sorted({key[0] for key in common if a[key] != b[key]}, key=lambda x: int(x[1:]))
    return len(common), ka, kb, only_a, only_b, p, diff_samples


def coverage_bands(rng):
    """Cluster-bootstrap bands for the coverage-vs-runs curves (designed replies, S1-S10)."""
    gt = cc.load_ground_truth()
    pools = cc.build_pools()
    samples = list(gt)
    ks = [1, 2, 5, 10, 20, 80]
    names = ["Stage 3 v1 (words from the binary)", "Stage 3 v2 (+ words from the prompt)", "hand-written by us (oracle)"]
    J = 400
    res = {}
    for name in names:
        draws = {}                                   # (sample, k) -> list of J hit counts
        for s in samples:
            for k in ks:
                draws[(s, k)] = [cc.coverage_at_k(pools[name].get(s, []), gt[s], k, rng) for _ in range(J)]
        total = {s: len(gt[s]) for s in samples}
        row = []
        for k in ks:
            point = sum(draws[(s, k)][0] for s in samples)
            means = sum(sum(draws[(s, k)]) / J for s in samples) / sum(total.values())
            vals = []
            for _ in range(2000):
                num = den = 0
                for _ in samples:
                    s = rng.choice(samples)
                    num += draws[(s, k)][rng.randrange(J)]
                    den += total[s]
                vals.append(num / den)
            vals.sort()
            row.append((k, means, vals[int(0.025 * 2000)], vals[int(0.975 * 2000) - 1]))
        res[name] = row
    return res


# ---------------------------------------------------------------------------
def main():
    rng = random.Random(SEED)
    dev, blind = from_behaviour_map()
    held = from_heldout()
    md = ["# Statistics for the report (generated by `final/stats.py`)", "",
          "How to read: **k/n** behaviours found; **Wilson** and **exact** are 95 % intervals that treat every behaviour as "
          "independent (too narrow, because behaviours of one sample are correlated); **cluster bootstrap** resamples whole "
          "samples (the more honest one, but rough with 5-10 samples). Nothing here proves a strategy is better in general: "
          "the test sets are small and were written by a few helpers.", ""]
    csv_rows = []

    def block(title, data, strategies, note=""):
        md.extend(["## " + title, ""])
        if note:
            md.extend([note, ""])
        md.extend(["| Strategy | found | share | Wilson 95 % | exact 95 % | cluster bootstrap 95 % |", "|---|---|---|---|---|---|"])
        for st in strategies:
            if st not in data or not data[st]:
                continue
            items = [(key[0], v) for key, v in data[st].items()]
            r = interval_row(st, items, rng)
            # all-or-nothing results make the bootstrap over samples collapse to a point; say so instead of showing "0 %-0 %"
            boot = "n/a (all or none; use exact)" if r["k"] in (0, r["n"]) else "%s-%s" % (pct(r["boot"][0]), pct(r["boot"][1]))
            md.append("| %s | %d/%d (%d samples) | %s | %s-%s | %s-%s | %s |" % (
                st, r["k"], r["n"], r["samples"], pct(r["k"] / r["n"]), pct(r["wilson"][0]), pct(r["wilson"][1]),
                pct(r["exact"][0]), pct(r["exact"][1]), boot))
            csv_rows.append([title, st, r["k"], r["n"], r["samples"], "%.3f" % r["wilson"][0], "%.3f" % r["wilson"][1],
                             "%.3f" % r["exact"][0], "%.3f" % r["exact"][1], "%.3f" % r["boot"][0], "%.3f" % r["boot"][1]])
        md.append("")

    block("A. Behaviours found on S1-S10 (development set, 23 behaviours)", dev, ["revoked", "fixed", "v1", "v2", "v3"],
          "Built with or after the tool: this is the *optimistic* set. `fixed` = 13 one-line replies written at the start.")
    block("B. Behaviours found on S11-S15 (first blind set, S14 excluded: 10 reachable behaviours)", blind,
          ["revoked", "fixed", "hand", "v1", "v2", "v3"],
          "`v3` was run on S11-S13 only (7 behaviours); `hand` = replies written by us after reading the answer sheet (not blind).")
    block("C. Behaviours found on S16-S20 (held-out, 11 behaviours; 9 reachable by a fixed reply)", held,
          ["revoked", "generic", "v1", "v2", "v4", "v3", "v4+model", "oracle"],
          "`oracle` reaches 9/11 because S20 needs a random per-run tag no fixed reply can contain.")

    # ---- paired comparisons
    md.extend(["## D. Paired comparisons (same behaviours, exact sign test)", "",
               "b = found only by the first strategy, c = found only by the second. p is from a two-sided binomial test on "
               "b + c; behaviours of a sample are correlated and no correction is made for the number of comparisons, so "
               "treat p as a rough guide.", "",
               "| Set | A vs B | compared | A found | B found | b | c | p | samples that differ |", "|---|---|---|---|---|---|---|---|---|"])
    pairs = [("S1-S10", dev, "v2", "v1"), ("S1-S10", dev, "v3", "v1"), ("S1-S10", dev, "v3", "v2"),
             ("S11-S15", blind, "v2", "v1"), ("S11-S15", blind, "v3", "v1"), ("S11-S15", blind, "v3", "v2"),
             ("S16-S20", held, "v4", "v1"), ("S16-S20", held, "v4", "v2"), ("S16-S20", held, "v3", "v1"),
             ("S16-S20", held, "v4+model", "v4"), ("S16-S20", held, "v4+model", "v3"), ("S16-S20", held, "v4+model", "v1"),
             ("S16-S20", held, "v4+model", "revoked")]
    for name, data, a, b in pairs:
        n, ka, kb, oa, ob, p, ds = paired(data[a], data[b])
        md.append("| %s | %s vs %s | %d | %d | %d | %d | %d | %.3f | %s |" % (name, a, b, n, ka, kb, oa, ob, p, ", ".join(ds) or "-"))
    md.append("")

    # ---- design set vs unseen samples
    md.extend(["## E. Does the result hold on samples the tool was not built around? (Fisher exact test)", "",
               "Pools S11-S15 and S16-S20 (reachable behaviours) against S1-S10. The blind samples were written by other "
               "helper sessions; S1-S10 by us with the tool. Caveat for v2: it was designed after S7-S10 failed, so its 100 % "
               "on S1-S10 is a fitted result and the drop is partly the cost of fitting.", "",
               "| Strategy | S1-S10 | unseen S11-S20 | drop (points) | Fisher p |", "|---|---|---|---|---|"])
    for st in ("v1", "v2", "v3"):
        u = dict(blind.get(st, {}))
        u.update(held.get(st, {}))
        k1, n1 = sum(dev[st].values()), len(dev[st])
        k2, n2 = sum(u.values()), len(u)
        p = sps.fisher_exact([[k1, n1 - k1], [k2, n2 - k2]])[1]
        note = "  (S11-S13 and S16-S20 only)" if st == "v3" else ""
        md.append("| %s | %d/%d = %s | %d/%d = %s%s | %.0f | %s |" % (st, k1, n1, pct(k1 / n1), k2, n2, pct(k2 / n2), note,
                                                                 100 * (k1 / n1 - k2 / n2), "<0.001" if p < 0.001 else "%.3f" % p))
    md.append("")

    # ---- transcribed counts
    md.extend(["## F. Other counts (transcribed from FINAL_PROGRESS.md; the source is given)", "",
               "| What | k/n | Wilson 95 % | exact 95 % | source |", "|---|---|---|---|---|"])
    for label, k, n, src in TRANSCRIBED:
        w, e = wilson(k, n), exact(k, n)
        md.append("| %s | %d/%d | %s-%s | %s-%s | %s |" % (label, k, n, pct(w[0]), pct(w[1]), pct(e[0]), pct(e[1]), src))
        csv_rows.append(["F transcribed", label, k, n, "", "%.3f" % w[0], "%.3f" % w[1], "%.3f" % e[0], "%.3f" % e[1], "", ""])
    md.extend(["", "Reading: \"12/12\" does not mean 100 %%; with 12 trials the exact 95 %% lower bound is %s. A perfect score on a small set "
               "only rules out a poor method." % pct(exact(12, 12)[0]), ""])

    # ---- coverage bands
    md.extend(["## G. Coverage-vs-runs with bands that include the choice of samples", "",
               "Share of the 23 behaviours of S1-S10 found when every sample gets k replies from the pool of designed replies. "
               "Mean over 400 random draws per sample; interval = 2.5-97.5 percentile when samples are also resampled "
               "(2000 times). Compare with the old figure, whose band only shows which replies were drawn.", ""])
    bands = coverage_bands(rng)
    ks = [k for k, _, _, _ in next(iter(bands.values()))]
    md.append("| Strategy | " + " | ".join("k=%d" % k for k in ks) + " |")
    md.append("|---|" + "---|" * len(ks))
    for name, row in bands.items():
        md.append("| %s | %s |" % (name, " | ".join("%s (%s-%s)" % (pct(m), pct(lo), pct(hi)) for _, m, lo, hi in row)))
        for k, m, lo, hi in row:
            csv_rows.append(["G coverage band", name, "k=%d" % k, "", "", "", "", "", "", "%.3f" % lo, "%.3f" % hi])
    md.extend(["", "Note: these pools are replies we designed, so k=1 is not the single-run baseline of a real model (that is in "
               "`h3_scores.md`: about 5.5 of 23 for one run of the 7B model).", ""])

    md.extend(["## What these statistics do not cover", "",
               "- Sampling of the *samples*: 10 + 5 + 5 programs written by three authors in a few styles; the bootstrap treats them as "
               "a random draw from a larger population, which they are not.",
               "- Dependence between behaviours of one sample, and between S12-S15 style choices and what the tool can read.",
               "- Choices made after seeing results (v2 after S7-S10, decoders after S12-S15, the compact-JSON server option after the first "
               "H1 attempt): these inflate every development-set number and are why sections B and C matter more than A.",
               "- Multiple comparisons: section D lists 13 tests with no correction; a single p below 0.05 there would not count as evidence."])

    with open(os.path.join(OUT, "stats.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    with open(os.path.join(OUT, "stats_intervals.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["table", "label", "k", "n", "samples", "wilson_lo", "wilson_hi", "exact_lo", "exact_hi", "boot_lo", "boot_hi"])
        w.writerows(csv_rows)
    print("\n".join(md))


if __name__ == "__main__":
    main()
