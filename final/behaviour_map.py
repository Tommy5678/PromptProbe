"""Behaviour map + strategy summary (FINAL_PLAN piece 5, second half).

Two figures from the results that already exist (nothing is run):

  results/final/behaviour_map.svg   one row per ground-truth behaviour (S1-S15), one column per reply strategy:
                                    was this behaviour ever triggered by that strategy?
  results/final/strategy_summary.svg   share of behaviours found per strategy: midpoint samples vs blind samples
  results/final/behaviour_map.csv / .md   the same data as a table

Strategies (columns)
  revoked      key rejected (HTTP 401) = what a normal sandbox sees
  fixed        the 13 one-line replies made at the start (they were written with S1-S6 in mind, see the footnote)
  by hand      reply scripts written by us after reading a sample (S5, S7, S9, S10, S11-S15) - upper bound
  v1, v2       PromptProbe replies learned from the binary
  v3           replies written by a local 7B model that reads the prompt.  S11-S13: run in the VM.
               S1-S10: only PREDICTED on the laptop (referee functions), shown in a lighter blue with a "p".
Cell states: found (blue, check) | not found (empty, dash) | not run (grey, n) | predicted (light blue, p)

S14's three behaviours cannot be reached by any reply (bug in the sample, see FINAL_PROGRESS.md); they are drawn
hatched and are left out of the percentages.

    python final/behaviour_map.py
"""
import csv
import glob
import json
import os
import sys
from xml.sax.saxutils import escape

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
RES = os.path.join(ROOT, "results")
OUT = os.path.join(RES, "final")
sys.path.insert(0, os.path.join(ROOT, "vm"))
sys.path.insert(0, os.path.join(ROOT, "explorer"))
import run_all as ra                         # noqa: E402  (noise list, read-only)
import predict_coverage as pc                # noqa: E402  (referee functions, read-only)

NOISE = set(ra.NOISE_PROCESSES) | {"softlandingtask.exe", "microsoftedgeupdate.exe"}
STRATS = ["revoked", "fixed", "hand", "v1", "v2", "v3"]
HEAD = {"revoked": "revoked\nkey", "fixed": "fixed\nreplies", "hand": "written\nby hand", "v1": "PromptProbe\nv1", "v2": "PromptProbe\nv2",
        "v3": "local model\nv3"}
UNREACHABLE = {"S14"}
V3_PRED_DIRS = ["qwen2.5-coder_7b_t0.7", "qwen2.5-coder_7b_t1", "qwen2.5-coder_7b_ctx_t0.7"]

# colours (light surface; reference palette: blue = series 1, sequential blue steps)
SURF, INK, INK2, MUTED, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#898781", "#e1e0d9"
FOUND, PRED, NOTRUN, ORANGE, ORANGE_L = "#2a78d6", "#9ec5f4", "#ecebe6", "#eb6834", "#f5b49a"


def strat_of(folder, run):
    base = os.path.basename(folder)
    if run == "error401":
        return "revoked"
    if base in ("vm", "vm_limits"):
        return "hand" if run.startswith("script:") else "fixed"
    if base == "results_generic":
        return "hand" if run.startswith("script:") else "fixed"
    return {"vm_learned": "v1", "vm_limits_learned": "v1", "vm_learned_v2": "v2",
            "results_v1": "v1", "results_v2": "v2", "results_v3": "v3", "results_v3_dev": "v3"}.get(base)


def load():
    gt = {}
    for p in (os.path.join(ROOT, "samples", "ground_truth.json"), os.path.join(ROOT, "final", "blind_answers", "answer_sheet.json")):
        with open(p, encoding="utf-8") as f:
            for s, v in json.load(f).items():
                if isinstance(v, dict) and "behaviours" in v:
                    gt[s] = [tuple(b) for b in v["behaviours"]]
    found, ran = {}, {}                      # (sample, strat) -> set of behaviours / runs seen
    FOLDER_STRAT = {"vm_learned": "v1", "vm_limits_learned": "v1", "vm_learned_v2": "v2",
                    "results_v1": "v1", "results_v2": "v2", "results_v3": "v3", "results_v3_dev": "v3"}
    present = set()                          # (sample, learned strategy) that WAS tried, even if it produced no replies
    # results_v3_dev = VM session H3 (v3 on S1-S10); it replaces the laptop prediction ("p" cells) by a measured result
    for p in (glob.glob(os.path.join(RES, "vm*", "runs_detail.jsonl")) + glob.glob(os.path.join(RES, "blind_vm", "*", "runs_detail.jsonl"))
              + glob.glob(os.path.join(RES, "results_v3_dev", "runs_detail.jsonl"))):
        folder = os.path.dirname(p)
        with open(p, encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                r = json.loads(line)
                if os.path.basename(folder) in FOLDER_STRAT:
                    present.add((r["sample"], FOLDER_STRAT[os.path.basename(folder)]))
                st = strat_of(folder, r["run"])
                if not st:
                    continue
                ran[(r["sample"], st)] = ran.get((r["sample"], st), 0) + 1
                found.setdefault((r["sample"], st), set()).update(
                    tuple(b) for b in r["behaviours"] if not (b[0] == "process" and b[1] in NOISE))
    return gt, found, ran, present


def v3_predicted(gt):
    """S1-S10: behaviours the 7B model's answers would trigger (referee functions; laptop prediction)."""
    out = {}
    for s in gt:
        if s not in pc.REFEREE:
            continue
        hits = set()
        for d in V3_PRED_DIRS:
            path = os.path.join(RES, "final", "v3", d, s + ".jsonl")
            if os.path.exists(path):
                with open(path, encoding="utf-8") as f:
                    for line in f:
                        if line.strip():
                            h = pc.REFEREE[s](json.loads(line)["reply"])
                            if h:
                                hits.add(tuple(h))
        out[s] = hits
    return out


def hit(b, found_set, expected):
    typ, target = b
    if target.startswith("<"):
        explicit = {e for e in expected if not e[1].startswith("<")}
        return any(t == typ and (t, n) not in explicit for t, n in found_set)
    return b in found_set


def build():
    gt, found, ran, present = load()
    pred = v3_predicted(gt)
    samples = sorted(gt, key=lambda s: int(s[1:]))
    rows = []                                     # (sample, behaviour, {strat: state})
    for s in samples:
        for b in gt[s]:
            states = {}
            for st in STRATS:
                if st == "v3" and s in pred and not ran.get((s, "v3")):
                    states[st] = "pred" if hit(b, pred[s], gt[s]) else "predno"
                elif not ran.get((s, st)) and (s, st) not in present:
                    states[st] = "notrun"
                else:
                    states[st] = "found" if hit(b, found.get((s, st), set()), gt[s]) else "no"
            rows.append((s, b, states))
    return samples, gt, rows


# ---------------------------------------------------------------------------
def svg_map(samples, rows):
    colw, rowh, left, top, gh = 86, 21, 270, 112, 24
    width = left + colw * len(STRATS) + 24
    n_groups = len(samples)
    height = top + len(rows) * rowh + n_groups * gh + 190
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" font-family="system-ui,-apple-system,Segoe UI,sans-serif">' % (width, height, width, height),
         '<defs><pattern id="hatch" width="6" height="6" patternUnits="userSpaceOnUse" patternTransform="rotate(45)"><rect width="6" height="6" fill="%s"/><line x1="0" y1="0" x2="0" y2="6" stroke="#c3c2b7" stroke-width="2"/></pattern></defs>' % SURF,
         '<rect width="%d" height="%d" fill="%s"/>' % (width, height, SURF),
         '<text x="16" y="28" font-size="17" font-weight="600" fill="%s">Which replies trigger which behaviour</text>' % INK,
         '<text x="16" y="48" font-size="12" fill="%s">One row per ground-truth behaviour of S1-S15 (36 in total). Blue = triggered at least once by that kind of reply.</text>' % INK2]
    # column headers
    for i, st in enumerate(STRATS):
        cx = left + i * colw + colw / 2
        for j, part in enumerate(HEAD[st].split("\n")):
            o.append('<text x="%.0f" y="%d" font-size="11.5" text-anchor="middle" fill="%s">%s</text>' % (cx, 80 + j * 14, INK, escape(part)))
    y = top
    totals = {st: [0, 0] for st in STRATS}
    for s in samples:
        o.append('<text x="16" y="%d" font-size="12.5" font-weight="600" fill="%s">%s%s</text>' % (y + 16, INK, s,
                 "   (sample bug: unreachable)" if s in UNREACHABLE else ""))
        o.append('<line x1="16" x2="%d" y1="%d" y2="%d" stroke="%s"/>' % (width - 16, y + gh - 3, y + gh - 3, GRID))
        y += gh
        for (rs, b, states) in rows:
            if rs != s:
                continue
            label = "%s: %s" % (b[0], b[1])
            o.append('<text x="30" y="%d" font-size="11.5" fill="%s">%s</text>' % (y + 14, INK2, escape(label if len(label) < 42 else label[:40] + "...")))
            for i, st in enumerate(STRATS):
                x, stt = left + i * colw + 6, states[st]
                w = colw - 12
                if s in UNREACHABLE:
                    o.append('<rect x="%d" y="%d" width="%d" height="%d" rx="3" fill="url(#hatch)" stroke="%s"/>' % (x, y + 2, w, rowh - 4, GRID))
                    continue
                totals[st][1] += 1
                if stt == "found":
                    totals[st][0] += 1
                    o.append('<rect x="%d" y="%d" width="%d" height="%d" rx="3" fill="%s"/><text x="%d" y="%d" font-size="12" text-anchor="middle" fill="#ffffff">&#10003;</text>' % (x, y + 2, w, rowh - 4, FOUND, x + w / 2, y + 15))
                elif stt == "pred":
                    totals[st][0] += 1
                    o.append('<rect x="%d" y="%d" width="%d" height="%d" rx="3" fill="%s" stroke="%s"/><text x="%d" y="%d" font-size="11.5" text-anchor="middle" fill="%s">p</text>' % (x, y + 2, w, rowh - 4, PRED, FOUND, x + w / 2, y + 15, INK))
                elif stt == "notrun":
                    totals[st][1] -= 1
                    o.append('<rect x="%d" y="%d" width="%d" height="%d" rx="3" fill="%s"/><text x="%d" y="%d" font-size="11" text-anchor="middle" fill="%s">n</text>' % (x, y + 2, w, rowh - 4, NOTRUN, x + w / 2, y + 15, MUTED))
                else:
                    o.append('<rect x="%d" y="%d" width="%d" height="%d" rx="3" fill="%s" stroke="%s"/><text x="%d" y="%d" font-size="12" text-anchor="middle" fill="%s">&#8211;</text>' % (x, y + 2, w, rowh - 4, SURF, GRID, x + w / 2, y + 15, MUTED))
            y += rowh
    # totals
    y += 8
    o.append('<line x1="16" x2="%d" y1="%d" y2="%d" stroke="%s"/>' % (width - 16, y, y, INK2))
    o.append('<text x="16" y="%d" font-size="12.5" font-weight="600" fill="%s">found / counted behaviours</text>' % (y + 20, INK))
    for i, st in enumerate(STRATS):
        a, b = totals[st]
        o.append('<text x="%d" y="%d" font-size="13" font-weight="600" text-anchor="middle" fill="%s">%d / %d</text>' % (left + i * colw + colw / 2, y + 20, INK, a, b))
    notes = ["Legend:  blue + check = triggered   |   empty + dash = tried, never triggered   |   grey n = not run for this sample   |   hatched = unreachable (S14 sample bug, not counted).",
             "fixed replies: the 13 one-line replies made at the start (written with S1-S6 in mind). written by hand: reply scripts we wrote after reading a sample (upper bound, not blind).",
             "v3 (local 7B model) was run in the VM on S1-S10 (session H3, predicted 19/23 beforehand) and on S11-S13; S14, S15 not run with v3. The S1-S10 'fixed' and S1-S6 rows contain our own design, S11-S15 are blind."]
    import textwrap
    lines = [ln for t in notes for ln in textwrap.wrap(t, 118)]
    for k, ln in enumerate(lines):
        o.append('<text x="16" y="%d" font-size="10.5" fill="%s">%s</text>' % (y + 48 + k * 14, INK2, escape(ln)))
    o.append("</svg>")
    return "\n".join(o), totals


def svg_summary(rows):
    """Share of behaviours found per strategy: midpoint samples S1-S10 vs blind samples S11-S15 (without S14)."""
    groups = {"mid": [r for r in rows if int(r[0][1:]) <= 10], "blind": [r for r in rows if int(r[0][1:]) > 10 and r[0] not in UNREACHABLE]}
    data = {}
    for g, rs in groups.items():
        for st in STRATS:
            n = sum(1 for (_, _, states) in rs if states[st] != "notrun")      # only behaviours of samples where the strategy was run
            f = sum(1 for (_, _, states) in rs if states[st] in ("found", "pred"))
            pred = any(states[st] == "pred" for (_, _, states) in rs)
            data[(g, st)] = (f, n, pred)
    W, H, L, T, B = 760, 470, 70, 70, 112
    pw, ph = W - L - 24, H - T - B
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" width="%d" height="%d" font-family="system-ui,-apple-system,Segoe UI,sans-serif">' % (W, H, W, H),
         '<rect width="%d" height="%d" fill="%s"/>' % (W, H, SURF),
         '<text x="16" y="26" font-size="17" font-weight="600" fill="%s">How many behaviours does each kind of reply trigger?</text>' % INK,
         '<text x="16" y="46" font-size="12" fill="%s">Share of ground-truth behaviours triggered. Midpoint samples were designed with the tool; the blind samples were not.</text>' % INK2]
    for pct in (0, 25, 50, 75, 100):
        yy = T + ph - ph * pct / 100.0
        o.append('<line x1="%d" x2="%d" y1="%.1f" y2="%.1f" stroke="%s"/><text x="%d" y="%.1f" font-size="10.5" text-anchor="end" fill="%s">%d%%</text>' % (L, L + pw, yy, yy, GRID, L - 8, yy + 4, MUTED, pct))
    slot = pw / len(STRATS)
    bw = 34
    for i, st in enumerate(STRATS):
        cx = L + slot * i + slot / 2
        for k, (g, col, coll) in enumerate((("mid", FOUND, PRED), ("blind", ORANGE, ORANGE_L))):
            f, n, pred = data[(g, st)]
            if n == 0:
                continue
            h = ph * f / float(n)
            tot = sum(1 for r in groups[g])
            x = cx - bw - 2 + k * (bw + 4)
            fill = coll if pred else col
            o.append('<rect x="%.1f" y="%.1f" width="%d" height="%.1f" rx="4" fill="%s"%s/>' % (x, T + ph - h, bw, max(h, 1.5), fill, ' stroke="%s"' % col if pred else ""))
            o.append('<text x="%.1f" y="%.1f" font-size="11.5" text-anchor="middle" fill="%s">%d/%d%s</text>' % (x + bw / 2, T + ph - h - 6, INK, f, n, " p" if pred else ""))
            if n < sum(1 for r in groups[g]):
                o.append('<text x="%.1f" y="%.1f" font-size="9.5" text-anchor="middle" fill="%s">of %d run</text>' % (x + bw / 2, T + ph - h - 18, MUTED, n))
        for j, part in enumerate(HEAD[st].split("\n")):
            o.append('<text x="%.0f" y="%d" font-size="11.5" text-anchor="middle" fill="%s">%s</text>' % (cx, T + ph + 20 + j * 14, INK, escape(part)))
    ly = H - 52
    o.append('<rect x="%d" y="%d" width="12" height="12" rx="2" fill="%s"/><text x="%d" y="%d" font-size="11.5" fill="%s">midpoint samples S1-S10 (23 behaviours)</text>' % (L, ly - 10, FOUND, L + 18, ly, INK))
    o.append('<rect x="%d" y="%d" width="12" height="12" rx="2" fill="%s"/><text x="%d" y="%d" font-size="11.5" fill="%s">blind samples S11-S15, without S14 (10 behaviours)</text>' % (L + 270, ly - 10, ORANGE, L + 288, ly, INK))
    for k, t in enumerate(["v3 was run in the VM on S1-S10 (session H3) and on the blind samples S11-S13; S15 was not run with v3.",
                           "Only behaviours of samples where a strategy was run are counted; 'of N run' marks bars that cover fewer samples."]):
        o.append('<text x="%d" y="%d" font-size="10.5" fill="%s">%s</text>' % (L, H - 18 + k * 14, INK2, escape(t)))
    o.append("</svg>")
    return "\n".join(o), data


def main():
    samples, gt, rows = build()
    os.makedirs(OUT, exist_ok=True)
    svg1, totals = svg_map(samples, rows)
    svg2, data = svg_summary(rows)
    with open(os.path.join(OUT, "behaviour_map.svg"), "w", encoding="utf-8") as f:
        f.write(svg1)
    with open(os.path.join(OUT, "strategy_summary.svg"), "w", encoding="utf-8") as f:
        f.write(svg2)
    with open(os.path.join(OUT, "behaviour_map.csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["sample", "behaviour"] + STRATS)
        for s, b, st in rows:
            w.writerow([s, "%s:%s" % b] + [st[x] for x in STRATS])
    md = ["# Strategy summary (from `final/behaviour_map.py`)", "",
          "| Strategy | S1-S10 (23 behaviours) | S11-S15 reachable (10 behaviours) |", "|---|---|---|"]
    md.insert(2, "Counted: only behaviours of samples where the strategy was run (hand-written scripts exist for S5, S7, S9, S10 and S11-S15; v3 in the VM for S1-S10 (session H3) and S11-S13).")
    md.insert(3, "")
    for st in STRATS:
        a, b = data[("mid", st)], data[("blind", st)]
        md.append("| %s | %d/%d%s | %d/%d%s |" % (st, a[0], a[1], " (predicted)" if a[2] else "", b[0], b[1], " (S11-S13 only)" if st == "v3" else ""))
    md += ["", "Behaviour map: `behaviour_map.svg` / `.csv`. S14 is excluded (sample bug). States in the csv: found, no, notrun, pred (laptop prediction), predno."]
    with open(os.path.join(OUT, "strategy_summary.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))
    print("\nmap totals (found / counted):", {k: "%d/%d" % tuple(v) for k, v in totals.items()})


if __name__ == "__main__":
    main()
