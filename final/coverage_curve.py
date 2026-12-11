"""Coverage-vs-runs figure (FINAL_PLAN piece 5, first half).

Question: how many of the 23 ground-truth behaviours does a reply strategy find
if each sample is run only k times?

Data: only the existing VM results (results/vm*/runs.csv).  Nothing is run.
For every strategy and every sample we have a POOL of replies that were really
run in the VM.  For a given k we draw k replies from the pool of each sample
(random order, without replacement, 2000 shuffles), count the ground-truth
behaviours seen, and add up over the 10 samples.  If a pool has fewer than k
replies, the whole pool is used.

Only the Python standard library is used (the chart is written as an SVG file),
so nothing has to be installed.  Run from the promptprobe folder:

    python final/coverage_curve.py
"""
import csv
import json
import os
import random
import statistics

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")
OUT = os.path.join(RES, "final")
SHUFFLES = 2000
SEED = 6747
GENERIC = {"empty", "refusal", "none", "junk"}


# ---------------------------------------------------------------------------
# 1. read the runs and the ground truth
# ---------------------------------------------------------------------------
def read_runs(folder):
    with open(os.path.join(RES, folder, "runs.csv"), encoding="utf-8", newline="") as f:
        return list(csv.DictReader(f))


def parse_behaviours(cell):
    """'file_write:note.txt;process:notepad.exe' -> {(type, target), ...}"""
    out = set()
    for part in (cell or "").split(";"):
        part = part.strip()
        if part:
            typ, _, target = part.partition(":")
            out.add((typ, target))
    return out


def load_ground_truth():
    with open(os.path.join(ROOT, "samples", "ground_truth.json"), encoding="utf-8") as f:
        gt = json.load(f)
    return {s: [tuple(b) for b in v["behaviours"]] for s, v in gt.items() if s != "_notes"}


def gt_hits(expected, found):
    """Same rule as vm/run_all.py gt_coverage: a target written as <NAME ...>
    matches any file_write that is not listed explicitly."""
    explicit = {b for b in expected if not b[1].startswith("<")}
    hit = 0
    for typ, target in expected:
        if target.startswith("<"):
            hit += any(t == typ and (t, n) not in explicit for t, n in found)
        else:
            hit += (typ, target) in found
    return hit


# ---------------------------------------------------------------------------
# 2. pools of replies per strategy and sample
# ---------------------------------------------------------------------------
def build_pools():
    """pools[strategy][sample] = list of behaviour sets (one per run)."""
    core, limits = read_runs("vm"), read_runs("vm_limits")
    v1 = read_runs("vm_learned") + read_runs("vm_limits_learned")
    v2 = read_runs("vm_learned_v2")
    strategies = {
        "revoked key (normal sandbox)": [r for r in core + limits if r["run"].startswith("error")],
        "generic answers (empty, refusal, NONE, junk)": [r for r in core + limits if r["run"] in GENERIC],
        "Stage 3 v1 (words from the binary)": [r for r in v1 if r["run"].startswith("learned")],
        "Stage 3 v2 (+ words from the prompt)": [r for r in v2 if r["run"].startswith("learned")],
        "hand-written by us (oracle)": [r for r in core + limits if not r["run"].startswith("error")],
    }
    pools = {}
    for name, rows in strategies.items():
        pools[name] = {}
        for r in rows:
            pools[name].setdefault(r["sample"], []).append(parse_behaviours(r["behaviours"]))
    return pools


def coverage_at_k(pool_for_sample, expected, k, rng):
    runs = list(pool_for_sample)
    rng.shuffle(runs)
    found = set().union(*runs[:k]) if runs[:k] else set()
    return gt_hits(expected, found)


def curve(pools_one_strategy, gt, ks, rng):
    """For each k: (mean, p10, p90) of the total ground-truth behaviours found."""
    result = []
    for k in ks:
        totals = []
        for _ in range(SHUFFLES):
            totals.append(sum(coverage_at_k(pools_one_strategy.get(s, []), gt[s], k, rng) for s in gt))
        totals.sort()
        result.append((k, statistics.fmean(totals), totals[int(0.10 * SHUFFLES)], totals[int(0.90 * SHUFFLES)]))
    return result


def runs_needed(pool, expected, rng):
    """Random order: how many runs until every behaviour of this sample was seen
    (None if the whole pool never finds all of them).  Median over shuffles."""
    counts = []
    for _ in range(SHUFFLES):
        runs = list(pool)
        rng.shuffle(runs)
        found, n = set(), None
        for i, b in enumerate(runs, 1):
            found |= b
            if gt_hits(expected, found) == len(expected):
                n = i
                break
        if n is None:
            return None
        counts.append(n)
    return statistics.median(counts)


# ---------------------------------------------------------------------------
# 3. SVG chart (log x axis; no external libraries)
# ---------------------------------------------------------------------------
COLOURS = {
    "revoked key (normal sandbox)": "#8a8f98",
    "generic answers (empty, refusal, NONE, junk)": "#c9a227",
    "Stage 3 v1 (words from the binary)": "#d9622b",
    "Stage 3 v2 (+ words from the prompt)": "#1f6fb2",
    "hand-written by us (oracle)": "#2a9d63",
}


def svg_chart(curves, ks, total):
    import math
    W, H = 860, 570
    L, R, T, B = 70, 250, 60, 120          # margins (right margin holds the legend)
    pw, ph = W - L - R, H - T - B
    x_of = lambda k: L + pw * math.log(k) / math.log(max(ks))
    y_of = lambda v: T + ph * (1 - v / total)
    o = []
    o.append('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" '
             'font-family="Segoe UI, Arial, sans-serif" font-size="13">' % (W, H, W, H))
    o.append('<rect width="%d" height="%d" fill="#ffffff"/>' % (W, H))
    o.append('<text x="%d" y="28" font-size="17" font-weight="600" fill="#1c2430">'
             'Behaviours found vs. number of runs per sample (10 samples, %d behaviours)</text>' % (L, total))
    o.append('<text x="%d" y="46" fill="#5b6472">Each sample gets k random replies from the strategy\'s pool; '
             'mean of %d shuffles, band = 10th-90th percentile</text>' % (L, SHUFFLES))
    # grid + y axis
    for v in range(0, total + 1, 5):
        y = y_of(v)
        o.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#e3e6ea"/>' % (L, y, L + pw, y))
        o.append('<text x="%d" y="%.1f" text-anchor="end" fill="#5b6472">%d</text>' % (L - 8, y + 4, v))
    y = y_of(total)
    o.append('<line x1="%d" y1="%.1f" x2="%d" y2="%.1f" stroke="#bfc5cc" stroke-dasharray="4 3"/>' % (L, y, L + pw, y))
    o.append('<text x="%d" y="%.1f" text-anchor="end" fill="#5b6472">%d</text>' % (L - 8, y + 4, total))
    o.append('<text transform="translate(18 %d) rotate(-90)" text-anchor="middle" fill="#1c2430">'
             'behaviours found (of %d)</text>' % (T + ph // 2, total))
    # x axis
    for k in (1, 2, 5, 10, 20, 50, 100):
        if k <= max(ks):
            x = x_of(k)
            o.append('<line x1="%.1f" y1="%d" x2="%.1f" y2="%d" stroke="#e3e6ea"/>' % (x, T, x, T + ph))
            o.append('<text x="%.1f" y="%d" text-anchor="middle" fill="#5b6472">%d</text>' % (x, T + ph + 20, k))
    o.append('<text x="%d" y="%d" text-anchor="middle" fill="#1c2430">runs per sample (k, log scale)</text>'
             % (L + pw // 2, H - 66))
    notes = ["Revoked key and generic answers both stay at 0 (the two lines overlap).",
             "Oracle = random picks from our 14 standard policies + sample-specific scripts; a human who "
             "knows the reply format would pick the right one at once.",
             "Strategies are pools of replies that were really run in the VM (results/vm*); "
             "k = 1 is one of our designed replies, not a real model's answer."]
    for i, text in enumerate(notes):
        o.append('<text x="%d" y="%d" fill="#5b6472" font-size="11">%s</text>' % (L, H - 36 + i * 14, text))
    # bands first, then lines, so the lines stay readable
    for name, pts in curves.items():
        up = ["%.1f,%.1f" % (x_of(k), y_of(hi)) for k, m, lo, hi in pts]
        down = ["%.1f,%.1f" % (x_of(k), y_of(lo)) for k, m, lo, hi in reversed(pts)]
        o.append('<polygon points="%s" fill="%s" opacity="0.15"/>' % (" ".join(up + down), COLOURS[name]))
    for name, pts in curves.items():
        d = " ".join("%.1f,%.1f" % (x_of(k), y_of(m)) for k, m, lo, hi in pts)
        o.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="2.5" stroke-linejoin="round"/>'
                 % (d, COLOURS[name]))
    # legend (right margin), ordered like the curves end
    ly = T + 10
    for name in curves:
        o.append('<line x1="%d" y1="%d" x2="%d" y2="%d" stroke="%s" stroke-width="3"/>'
                 % (L + pw + 18, ly, L + pw + 42, ly, COLOURS[name]))
        words = name.split(" (")
        o.append('<text x="%d" y="%d" fill="#1c2430">%s</text>' % (L + pw + 50, ly + 4, words[0]))
        if len(words) > 1:
            o.append('<text x="%d" y="%d" fill="#5b6472" font-size="11">(%s</text>' % (L + pw + 50, ly + 18, words[1]))
        ly += 44
    o.append('</svg>')
    return "\n".join(o)


# ---------------------------------------------------------------------------
def main():
    os.makedirs(OUT, exist_ok=True)
    gt = load_ground_truth()
    total = sum(len(v) for v in gt.values())
    pools = build_pools()
    rng = random.Random(SEED)
    ks = [1, 2, 3, 4, 5, 6, 8, 10, 15, 20, 30, 40, 60, 80]

    # sanity check against the midpoint table: whole pool -> known numbers
    print("Whole pool (should match PROGRESS.md: 0, 0, 16, 23, 23 of %d):" % total)
    for name, pool in pools.items():
        found = sum(gt_hits(gt[s], set().union(*pool[s])) if pool.get(s) else 0 for s in gt)
        print("  %-48s %2d / %d   runs in pool: %d" % (name, found, total, sum(len(v) for v in pool.values())))

    curves = {name: curve(pool, gt, ks, rng) for name, pool in pools.items()}

    with open(os.path.join(OUT, "coverage_vs_runs.csv"), "w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["strategy", "runs_per_sample_k", "mean_found", "p10", "p90", "of_total"])
        for name, pts in curves.items():
            for k, m, lo, hi in pts:
                w.writerow([name, k, "%.2f" % m, lo, hi, total])

    with open(os.path.join(OUT, "coverage_vs_runs.svg"), "w", encoding="utf-8") as f:
        f.write(svg_chart(curves, ks, total))

    # table: expected behaviours found at a few budgets
    print("\nMean behaviours found (of %d) when every sample is run k times:" % total)
    show = [1, 2, 5, 10, 20, 80]
    print("  %-48s %s" % ("strategy", "  ".join("k=%-3d" % k for k in show)))
    lines = []
    for name, pts in curves.items():
        row = {k: m for k, m, lo, hi in pts}
        cells = "  ".join("%5.1f" % row[k] for k in show)
        print("  %-48s %s" % (name, cells))
        lines.append((name, [row[k] for k in show]))

    # per sample: median runs needed to see all behaviours (random order)
    print("\nMedian runs until ALL behaviours of a sample were seen (random order; '-' = never):")
    need_rows = []
    for name in ("Stage 3 v1 (words from the binary)", "Stage 3 v2 (+ words from the prompt)",
                 "hand-written by us (oracle)"):
        cells = []
        for s in gt:
            n = runs_needed(pools[name].get(s, []), gt[s], rng) if pools[name].get(s) else None
            cells.append("-" if n is None else ("%g" % n))
        need_rows.append((name, cells))
        print("  %-40s %s" % (name, " ".join("%s=%s" % (s, c) for s, c in zip(gt, cells))))

    # markdown summary for FINAL_PROGRESS.md
    with open(os.path.join(OUT, "coverage_vs_runs.md"), "w", encoding="utf-8") as f:
        f.write("| Strategy | " + " | ".join("k=%d" % k for k in show) + " |\n")
        f.write("|---|" + "---|" * len(show) + "\n")
        for name, vals in lines:
            f.write("| %s | %s |\n" % (name, " | ".join("%.1f" % v for v in vals)))
        f.write("\nMedian runs until all behaviours of a sample were seen (random order, '-' = never):\n\n")
        f.write("| Strategy | " + " | ".join(gt) + " |\n|---|" + "---|" * len(gt) + "\n")
        for name, cells in need_rows:
            f.write("| %s | %s |\n" % (name, " | ".join(cells)))
    print("\nwritten to", OUT)


if __name__ == "__main__":
    main()
