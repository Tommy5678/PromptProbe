"""ABLATION: round 3 sources rebuilt -O2 -s (predictions in FINAL_PROGRESS.md, Phase 5 item 2). Same scoring rules as score_round3_static.py. Original docstring: Score blind round 3 (S21-S25 + B9-B12), STATIC part: Stage 1 extractor, v4 decoders, and the reply->action table.

Reads   final/blind_answers3/answer_sheet.json        (the helper's sheet, opened only after the predictions were committed)
        results/extract_round3/*.json                 (IDA extractor on the lab server, frozen tool-frozen-v5)
        results/blob_round3/*.json                    (v4 decoders)
        results/reply_action_round3/*.json            (static reply -> action table)
Writes  results/final/round3_o2_static_scores.md

Scoring rules were fixed BEFORE the run (FINAL_PROGRESS.md, "Blind round 3: PREDICTIONS", rules 1-6).  This script only
applies them; it never changes the tool.  Stage 1 uses the same frozen scorer as every other set (eval/score.py).

    python final/score_round3_static.py
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "eval"))
import score as sc          # noqa: E402  (read-only use of the frozen scorer)

SHEET = os.path.join(ROOT, "final", "blind_answers3", "answer_sheet.json")
EXTRACT = os.path.join(ROOT, "results", "extract_round3_o2")
TABLE = os.path.join(ROOT, "results", "reply_action_round3_o2")
OUT = os.path.join(ROOT, "results", "final", "round3_o2_static_scores.md")


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def behaviour_set(entry):
    """Sheet behaviours as a set of (type, name); reply-chosen file names become ('file_write', '*')."""
    out = set()
    for typ, name in entry.get("behaviours", []):
        out.add((typ, "*" if name.startswith("<") else name.lower()))
    return out


def table_pairs(d):
    """(word, action type, action targets) of every linked pair in the table JSON ('pairs' list written by reply_action_table.py)."""
    return [(p["word"], p["type"], [t.lower() for t in p.get("targets", [])]) for p in d.get("pairs", [])]


def main():
    sheet = load(SHEET)
    ids = sorted(sheet, key=lambda s: (s[0] != "S", int(s[1:])))
    md = ["# Blind round 3, static part: Stage 1, decoders, reply -> action table", "",
          "ABLATION (-O2 -s rebuild of the round 3 sources; predictions committed in 7f8d400 before the server run; sources and sheet known, so not blind). Same frozen scorer.", "",
          "## 1. Stage 1 extractor (IDA + frozen v5 extractor)", "",
          "Cells are TP/FN/FP.", "",
          "| Sample | keys sent | hosts | endpoints | models | prompts | works? |", "|---|---|---|---|---|---|---|"]
    totals = dict((f, [0, 0, 0]) for f in sc.FIELDS)
    detail, n_works = [], 0
    for s in ids:
        gt = sheet[s]
        data = load(os.path.join(EXTRACT, s + ".json"))
        summ = data["summary"]
        res, works, _, _ = sc.score_sample(gt, summ)
        n_works += works
        for fld in sc.FIELDS:
            for i in range(3):
                totals[fld][i] += res[fld][i]
        md.append("| %s | %s | %s | %s | %s | %s | %s |" % (
            s, *["%d/%d/%d" % res[fld] for fld in sc.FIELDS], "**yes**" if works else "no"))
        rep = summ.get("prompts", [])
        miss = [t for t in gt["prompts"] if not any(sc.prompt_match(t, r) for r in rep)]
        extra = [r for r in rep if not any(sc.prompt_match(t, r) for t in gt["prompts"])]
        detail.append("**%s** (%s, key source: %s)  reported keys=%s  hosts=%s  models=%s" % (
            s, gt.get("http_api"), gt.get("key_source"), summ.get("keys_sent"), summ.get("hosts"), summ.get("models")))
        if miss:
            detail.append("  - prompts missed: %s" % [m[:80] for m in miss])
        if extra:
            detail.append("  - prompts reported that are not in the sheet: %s" % [e[:80] for e in extra])
    md += ["", "**Works (keys, endpoints, models all right): %d of %d programs.**" % (n_works, len(ids)), "",
           "| Field | TP | FN | FP | Recall |", "|---|---|---|---|---|"]
    for fld in sc.FIELDS:
        tp, fn, fp = totals[fld]
        md.append("| %s | %d | %d | %d | %.2f |" % (fld, tp, fn, fp, tp / float(tp + fn) if tp + fn else 0))
    md += ["", "Per program:", ""] + detail

    md += ["", "## 2. v4 decoders (blob_decode.py)", ""]
    n_dec = 0
    for s in ids:
        p = os.path.join(ROOT, "results", "blob_round3_o2", s + ".json")
        d = load(p) if os.path.exists(p) else {}
        n_dec += len(d.get("blobs", []))
    md.append("Decodings found over all nine programs: **%d** (every key, host and prompt is a plain string, so nothing to decode: "
              "the decoders are neither tested nor needed on this set)." % n_dec)

    md += ["", "## 3. Static reply -> action table", "",
           "| Sample | kind | sheet behaviours | explained by the table | linked pairs | pairs with the right action | flagged (>= 1 pair) |",
           "|---|---|---|---|---|---|---|"]
    tot_beh = tot_exp = tot_pairs = tot_ok = 0
    flagged = {"imitation": 0, "ordinary": 0}
    kinds = {"imitation": 0, "ordinary": 0}
    notes = []
    for s in ids:
        gt = sheet[s]
        beh = behaviour_set(gt)
        pairs = table_pairs(load(os.path.join(TABLE, s + ".json")))
        got = set()
        ok = 0
        for words, typ, targets in pairs:
            hit = False
            for (bt, bn) in beh:
                if bt != typ:
                    continue
                if bt == "process" and bn in targets:
                    hit = True
                    got.add((bt, bn))
                if bt == "file_write":                       # file names: reply-chosen or fixed, any file_write pair counts
                    hit = True
                    got.add((bt, bn))
            ok += hit
        kinds[gt["kind"]] += 1
        flagged[gt["kind"]] += 1 if pairs else 0
        tot_beh += len(beh)
        tot_exp += len(got)
        tot_pairs += len(pairs)
        tot_ok += ok
        md.append("| %s | %s | %d | %d | %d | %d | %s |" % (s, gt["kind"], len(beh), len(got), len(pairs), ok, "yes" if pairs else "no"))
        if pairs:
            notes.append("**%s** pairs: %s" % (s, "; ".join("%s -> %s %s" % (w, t, tg) for w, t, tg in pairs)))
    md += ["", "Behaviours in the sheet's unit (a reply-chosen file name = ONE behaviour per program): **%d of %d explained**." % (tot_exp, tot_beh),
           "Pairs with the right action type: **%d of %d**." % (tot_ok, tot_pairs),
           "Programs with at least one linked pair: imitation **%d of %d**, ordinary **%d of %d**." % (
               flagged["imitation"], kinds["imitation"], flagged["ordinary"], kinds["ordinary"]), ""] + notes
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
