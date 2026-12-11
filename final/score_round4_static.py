"""Score blind round 4 (S26-S30 + B13-B15), STATIC part, for both builds (-O0 and -O2 -s): Stage 1, decoders, reply -> action table.

Adapted copy of final/score_round3_static.py / score_round3_o2.py (same frozen scorer eval/score.py, same table rules); it never changes the tool.
Reads   final/blind_answers4/answer_sheet.json          (opened only after the predictions (35aa6b6, tag round4-predictions)
                                                          and the static outputs (b2fd7c6, tag round4-static-outputs) were committed)
        results/extract_round4_{o0,o2}/*.json, results/blob_round4_{o0,o2}/*.json, results/reply_action_round4_{o0,o2}/*.json
Writes  results/final/round4_static_scores.md

    python final/score_round4_static.py
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "eval"))
import score as sc          # noqa: E402  (read-only use of the frozen scorer)

SHEET = os.path.join(ROOT, "final", "blind_answers4", "answer_sheet.json")
OUT = os.path.join(ROOT, "results", "final", "round4_static_scores.md")
BUILDS = [("o0", "-O0"), ("o2", "-O2 -s")]


def load(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def behaviour_set(entry):
    out = set()
    for typ, name in entry.get("behaviours", []):
        out.add((typ, "*" if name.startswith("<") else name.lower()))
    return out


def table_pairs(d):
    return [(p["word"], p["type"], [t.lower() for t in p.get("targets", [])]) for p in d.get("pairs", [])]


def main():
    sheet = load(SHEET)
    ids = sorted(sheet, key=lambda s: (s[0] != "S", int(s[1:])))
    md = ["# Blind round 4, static part (S26-S30 imitation, B13-B15 ordinary), `-O0` and `-O2 -s`", "",
          "Tool `tool-frozen-v6` (freeze check: only added files). Predictions: FINAL_PROGRESS.md \"Blind round 4: PREDICTIONS\" (35aa6b6, tag `round4-predictions`, partly "
          "informed by the safety read, said there). Static outputs committed before the sheet was opened (b2fd7c6, tag `round4-static-outputs`).", ""]
    summary = {}
    for b, label in BUILDS:
        ext = os.path.join(ROOT, "results", "extract_round4_" + b)
        blob = os.path.join(ROOT, "results", "blob_round4_" + b)
        tab = os.path.join(ROOT, "results", "reply_action_round4_" + b)
        md += ["## Build %s" % label, "", "### Stage 1 extractor (IDA + frozen extractor), cells TP/FN/FP", "",
               "| Sample | keys sent | hosts | endpoints | models | prompts | works? |", "|---|---|---|---|---|---|---|"]
        totals = dict((f, [0, 0, 0]) for f in sc.FIELDS)
        detail, n_works = [], 0
        for s in ids:
            gt = sheet[s]
            summ = load(os.path.join(ext, s + ".json"))["summary"]
            res, works, _, _ = sc.score_sample(gt, summ)
            n_works += works
            for fld in sc.FIELDS:
                for i in range(3):
                    totals[fld][i] += res[fld][i]
            md.append("| %s | %s | %s | %s | %s | %s | %s |" % (s, *["%d/%d/%d" % res[fld] for fld in sc.FIELDS], "**yes**" if works else "no"))
            rep = summ.get("prompts", [])
            miss = [t for t in gt["prompts"] if not any(sc.prompt_match(t, r) for r in rep)]
            extra = [r for r in rep if not any(sc.prompt_match(t, r) for t in gt["prompts"])]
            detail.append("**%s** (%s): keys=%s hosts=%s models=%s decoys=%s" % (s, gt.get("http_api"), summ.get("keys_sent"), summ.get("hosts"), summ.get("models"), summ.get("decoys")))
            if miss:
                detail.append("  - prompts missed: %s" % [m[:70] for m in miss])
            if extra:
                detail.append("  - prompts reported that are not in the sheet: %s" % [e[:70] for e in extra])
        md += ["", "**Works (keys, endpoints, models all right): %d of %d programs.**" % (n_works, len(ids)), "",
               "| Field | TP | FN | FP | Recall |", "|---|---|---|---|---|"]
        for fld in sc.FIELDS:
            tp, fn, fp = totals[fld]
            md.append("| %s | %d | %d | %d | %.2f |" % (fld, tp, fn, fp, tp / float(tp + fn) if tp + fn else 0))
        md += ["", "Per program:", ""] + detail

        md += ["", "### v4 decoders (blob_decode.py): the first blind test", "",
               "| Sample | hidden in the file (sheet) | decodings found | kinds |", "|---|---|---|---|"]
        n_dec = 0
        for s in ids:
            d = load(os.path.join(blob, s + ".json"))
            bl = d.get("blobs", [])
            n_dec += len(bl)
            md.append("| %s | %s | %d | %s |" % (s, "yes" if str(sheet[s].get("hidden", "")).startswith(("key", "host", "system", "hidden")) and not str(sheet[s]["hidden"]).startswith("not hidden") else "no",
                                                len(bl), ", ".join(sorted(set(k for x in bl for k in x["kinds"]))) or "-"))
        md += ["", "Decodings over the eight programs: **%d**." % n_dec]

        md += ["", "### Static reply -> action table", "",
               "| Sample | kind | sheet behaviours | explained by the table | linked pairs | pairs with the right action | flagged (>= 1 pair) |", "|---|---|---|---|---|---|---|"]
        tot_beh = tot_exp = tot_pairs = tot_ok = 0
        flagged = {"imitation": 0, "ordinary": 0}
        kinds = {"imitation": 0, "ordinary": 0}
        flags = {}
        for s in ids:
            gt = sheet[s]
            beh = behaviour_set(gt)
            pairs = table_pairs(load(os.path.join(tab, s + ".json")))
            got, ok = set(), 0
            for words, typ, targets in pairs:
                hit = False
                for (bt, bn) in beh:
                    if bt != typ:
                        continue
                    if bt == "process" and bn in targets:
                        hit = True
                        got.add((bt, bn))
                    if bt == "file_write":
                        hit = True
                        got.add((bt, bn))
                ok += hit
            kinds[gt["kind"]] += 1
            flagged[gt["kind"]] += 1 if pairs else 0
            flags[s] = bool(pairs)
            tot_beh += len(beh)
            tot_exp += len(got)
            tot_pairs += len(pairs)
            tot_ok += ok
            md.append("| %s | %s | %d | %d | %d | %d | %s |" % (s, gt["kind"], len(beh), len(got), len(pairs), ok, "yes" if pairs else "no"))
        md += ["", "Behaviours in the sheet's unit: **%d of %d explained**; pairs with the right action type: **%d of %d**; programs with >= 1 linked pair: "
               "imitation **%d of %d**, ordinary **%d of %d**." % (tot_exp, tot_beh, tot_ok, tot_pairs, flagged["imitation"], kinds["imitation"], flagged["ordinary"], kinds["ordinary"]), ""]
        summary[b] = (n_works, totals, n_dec)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
