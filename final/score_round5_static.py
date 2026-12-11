"""Score blind round 5 (S31-S35, B16-B17; Python, C#, PowerShell, C), STATIC part: every static method on every program.

Adapted copy of final/score_round4_static.py + final/baselines_yara_floss.py (same frozen scorer eval/score.py, same table rules).
Methods: IDA extractor | IDA + decoders | strings + regex | YARA key rules | FLOSS + regex | PyInstaller unpack + regex (Python only).
S35 is scored at -O0 (sheet entry S35) and -O2 -s (file S35_O2, same sheet entry).
Reads the outputs committed before the sheet was opened (tag round5-static-outputs) and final/blind_answers5/answer_sheet.json.
Writes results/final/round5_static_scores.md

    python final/score_round5_static.py
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "eval"))
import score as sc                                     # noqa: E402  (frozen scorer)
import compare_static as cs                            # noqa: E402  (with_blob)
from baselines_yara_floss import floss_regex, EMPTY    # noqa: E402

SHEET = os.path.join(ROOT, "final", "blind_answers5", "answer_sheet.json")
OUT = os.path.join(ROOT, "results", "final", "round5_static_scores.md")
R = os.path.join(ROOT, "results")
IDS = ["S31", "S32", "S33", "S34", "S35", "S35_O2", "B16", "B17"]
METHODS = ["IDA", "IDA+decoders", "strings+regex", "YARA keys", "FLOSS+regex", "PyInstaller unpack+regex"]
LANG = {"S31": "Python", "S32": "Python", "B16": "Python", "S33": "C#", "B17": "C#", "S34": "PowerShell", "S35": "C -O0", "S35_O2": "C -O2 -s"}


def load(p):
    if not os.path.exists(p):
        return None
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def summaries(fid):
    ida = load(os.path.join(R, "extract_round5", fid + ".json"))
    blob = load(os.path.join(R, "blob_round5", fid + ".json"))
    out = {"IDA": ida["summary"] if ida else EMPTY,
           "IDA+decoders": cs.with_blob(ida, blob) if ida else EMPTY,
           "strings+regex": (load(os.path.join(R, "static_round5", "strings", fid + ".json")) or {"summary": EMPTY})["summary"],
           "YARA keys": (load(os.path.join(R, "static_round5", "yara", fid + ".json")) or {"summary": EMPTY})["summary"],
           "FLOSS+regex": floss_regex(os.path.join(R, "baseline_floss", "R5", fid + ".json")) or None,
           "PyInstaller unpack+regex": (load(os.path.join(R, "static_round5", "pyi_unpack", fid + ".json")) or {}).get("summary")}
    return out


def main():
    sheet = load(SHEET)
    md = ["# Blind round 5, static part (S31-S35 imitation, B16-B17 ordinary; Python, C#, PowerShell, C)", "",
          "Tool `tool-frozen-v6` (freeze check: only added files). Predictions: FINAL_PROGRESS.md \"Blind round 5: PREDICTIONS\" (tag "
          "`round5-predictions`, partly informed by the safety read, said there). All static outputs committed before the sheet was opened "
          "(tag `round5-static-outputs`). `-` = method not applicable (FLOSS has no S34 because the program is a script; the unpacker is "
          "for PyInstaller files only). S34's strings/YARA columns read the `.ps1` text; IDA/FLOSS saw only our launcher.", "",
          "## 1. Sent keys (TP/FN/FP, ✔ = exactly right)", "",
          "| Program | language | how the key is stored (sheet) | " + " | ".join(METHODS) + " |", "|---|---|---|" + "---|" * len(METHODS)]
    tot = {m: [0, 0, 0, 0, 0] for m in METHODS}        # TP FN FP exact n
    prom = {m: [0, 0, 0] for m in METHODS}
    works = {m: 0 for m in METHODS}
    for fid in IDS:
        sid = fid.split("_")[0]
        gt = sheet[sid]
        summ = summaries(fid)
        cells = []
        for m in METHODS:
            s = summ[m]
            if s is None or (m == "FLOSS+regex" and fid == "S34"):
                cells.append("-")
                continue
            res, w, _, _ = sc.score_sample(gt, s)
            k = res["keys_sent"]
            ok = k[1] == 0 and k[2] == 0
            for i in range(3):
                tot[m][i] += k[i]
                prom[m][i] += res["prompts"][i]
            tot[m][3] += ok
            tot[m][4] += 1
            works[m] += w
            cells.append("%d/%d/%d%s" % (k[0], k[1], k[2], " ✔" if ok else ""))
        md.append("| %s | %s | %s | %s |" % (fid, LANG[fid], str(gt.get("key_source", ""))[:60].replace("|", "/"), " | ".join(cells)))
    md += ["", "| Method | keys TP/FN/FP | programs with exactly the right keys | prompts TP/FN/FP | programs that 'work' |", "|---|---|---|---|---|"]
    for m in METHODS:
        t = tot[m]
        md.append("| %s | %d/%d/%d | %d of %d | %d/%d/%d | %d of %d |" % (m, t[0], t[1], t[2], t[3], t[4], *prom[m], works[m], t[4]))

    md += ["", "## 2. Static reply -> action table (IDA-based; only S35 is native code)", "",
           "| Program | sheet behaviours | linked pairs | pairs with the right action type | flagged |", "|---|---|---|---|---|"]
    for fid in IDS:
        sid = fid.split("_")[0]
        d = load(os.path.join(R, "reply_action_round5", fid + ".json")) or {}
        pairs = d.get("pairs", [])
        beh = {(t, "*" if n.startswith("<") else n.lower()) for t, n in sheet[sid].get("behaviours", [])}
        ok = 0
        for p in pairs:
            tg = [x.lower() for x in p.get("targets", [])]
            ok += any(bt == p["type"] and (bt == "file_write" or bn in tg) for bt, bn in beh)
        md.append("| %s | %d | %d | %d | %s |" % (fid, len(beh), len(pairs), ok, "yes" if pairs else "no"))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
