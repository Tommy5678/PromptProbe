"""Learner v6 (replies from the static table) against v4 on S1-S25, on the laptop, with referees.  DEVELOPMENT DATA.

Every sample here was seen before v6 was written (v6 was designed on the S22 failure of round 3), so this is a
design-time check, not a test: it says whether v6 reaches what the table explains, and whether it loses anything v4 had.
The blind test of v6 is round 4.  Referees: explorer/predict_coverage.py (S1-S10), final/referee_blind.py (S11-S15),
final/referee_held.py (S16-S20), final/round3_predict_h2.py (S21-S25).  S14 is judged with the tolerant reader as
intended (the real sample is unreachable); S20 needs a per-run tag (0 for every fixed reply).

    python final/eval_v6_dev.py        ->  results/final/v6_dev_eval.md  and explorer/learned_v6_dev/<sample>.json
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "explorer"))
sys.path.insert(0, os.path.join(ROOT, "final"))
import predict_coverage as pc            # noqa: E402
import referee_blind as rb               # noqa: E402
import referee_held as rh                # noqa: E402
import round3_predict_h2 as r3           # noqa: E402
import learn_replies_v4 as lr4           # noqa: E402
import learn_replies_v6 as lr6           # noqa: E402

SETS = [  # (samples, extract dir, table dir, blob dir, answer sheet)
    (["S%d" % i for i in range(1, 11)], "results/extract", "results/reply_action", "results/blob_dev", "samples/ground_truth.json"),
    (["S%d" % i for i in range(11, 16)], "results/extract_blind", "results/reply_action", "results/blob_dev", "final/blind_answers/answer_sheet.json"),
    (["S%d" % i for i in range(16, 21)], "results/extract_heldout", "results/reply_action", "results/blob_heldout", "final/blind_answers2/answer_sheet.json"),
    (["S%d" % i for i in range(21, 26)], "results/extract_round3", "results/reply_action_round3", "results/blob_round3", "final/blind_answers3/answer_sheet.json"),
]
OUT_DIR = os.path.join(ROOT, "explorer", "learned_v6_dev")


def referee(sample, kind, text):
    n = int(sample[1:])
    if n <= 10:
        if kind != "text":
            return set()
        b = pc.REFEREE[sample](text)
        return {b} if b else set()
    if n <= 15:
        return rb.hits("S14fixed" if sample == "S14" else sample, kind, text)
    if n <= 20:
        return rh.hits(sample, kind, text)
    return r3.REF[sample](text) if kind == "text" else set()


def covered(gt_beh, found):
    explicit = {tuple(b) for b in gt_beh if not b[1].startswith("<")}
    hit = []
    for typ, target in gt_beh:
        if target.startswith("<"):
            ok = any(t == typ and (t, n) not in explicit for t, n in found)
        else:
            ok = (typ, target) in found
        hit.append("%s:%s" % (typ, target) if ok else None)
    return [h for h in hit if h]


def main():
    os.makedirs(OUT_DIR, exist_ok=True)
    md = ["# Learner v6 (table-driven replies) vs v4 on S1-S25, laptop referees: DEVELOPMENT DATA", "",
          "v6 was designed after round 3 on the S22 failure; every sample here was seen before. Numbers are design checks, not a test. "
          "Blind test: round 4.", "",
          "| Sample | ground truth | v4 found | v6 found | v6 replies (from table) | first v6 reply that adds something |", "|---|---|---|---|---|---|"]
    tot_gt = tot4 = tot6 = 0
    for samples, ext, tab, blob, sheet in SETS:
        gt = json.load(open(os.path.join(ROOT, sheet), encoding="utf-8"))
        for s in samples:
            p4 = lr4.learn_v4(s, os.path.join(ROOT, ext), os.path.join(ROOT, blob), None)
            p6 = lr6.learn_v6(s, os.path.join(ROOT, ext), os.path.join(ROOT, tab), os.path.join(ROOT, blob))
            with open(os.path.join(OUT_DIR, s + ".json"), "w", encoding="utf-8") as f:
                json.dump(p6, f, indent=2)
            f4, f6 = set(), set()
            for r in p4["replies"]:
                f4 |= referee(s, r.get("kind", "text"), r["text"])
            adder = None
            for r in p6["replies"]:
                b = referee(s, r.get("kind", "text"), r["text"])
                if b - f6 and adder is None and not r["why"].startswith("v4:"):
                    adder = r["text"][:40].replace("\n", "\\n")
                f6 |= b
            beh = gt[s]["behaviours"]
            h4, h6 = covered(beh, f4), covered(beh, f6)
            tot_gt += len(beh)
            tot4 += len(h4)
            tot6 += len(h6)
            flag = " **+%d**" % (len(h6) - len(h4)) if len(h6) > len(h4) else (" **LOST**" if len(h6) < len(h4) else "")
            md.append("| %s | %d | %d | %d%s | %d (%d) | %s |" % (s, len(beh), len(h4), len(h6), flag, len(p6["replies"]), p6["n_from_table"], adder or "-"))
    md += ["| **all** | %d | **%d** | **%d** | | |" % (tot_gt, tot4, tot6), "",
           "S14 counted with the tolerant reader; S20 unreachable by any fixed reply. v6 never drops a v4 reply, so it cannot lose a behaviour "
           "a referee gives v4; a LOST cell would mean a referee bug."]
    out = os.path.join(ROOT, "results", "final", "v6_dev_eval.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
