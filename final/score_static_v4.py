"""Static stage v4 = IDA extractor (Stage 1) + blob decoders (extractor/blob_decode.py), scored on the DEVELOPMENT samples S1-S15.

keys_sent   = IDA keys_sent  U  decoded keys that the code refers to (referenced = true)
prompts     = IDA prompts    U  decoded prompts
Everything else is taken from the IDA summary unchanged.  Uses the frozen scorer's rules (eval/score.py, read-only).
Held-out S16-S20 are NOT scored here (see final/score_static_v4_heldout.py, run only after tool-frozen-v4).

    python final/score_static_v4.py        ->  results/final/static_v4_dev.md
"""
import json
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "eval"))
import score as sc          # noqa: E402

GT = [os.path.join(ROOT, "samples", "ground_truth.json"), os.path.join(ROOT, "final", "blind_answers", "answer_sheet.json")]
IDA = [os.path.join(ROOT, "results", "extract"), os.path.join(ROOT, "results", "extract_blind")]
BLOB = os.path.join(ROOT, "results", "blob_dev")


def main():
    gt = {}
    for p in GT:
        with open(p, encoding="utf-8") as f:
            gt.update({k: v for k, v in json.load(f).items() if isinstance(v, dict) and "keys_sent" in v})
    rows, tot = [], {"old": [0, 0, 0], "new": [0, 0, 0]}
    ptot = {"old": [0, 0, 0], "new": [0, 0, 0]}
    for s in sorted(gt, key=sc.sample_key):
        summ, cands = None, []
        for d in IDA:
            p = os.path.join(d, s + ".json")
            if os.path.exists(p):
                with open(p, encoding="utf-8") as f:
                    full = json.load(f)
                    summ, cands = full["summary"], full["candidates"]
        with open(os.path.join(BLOB, s + ".json"), encoding="utf-8") as f:
            blob = json.load(f)["blobs"]
        new = json.loads(json.dumps(summ))
        for b in blob:
            for k in b["kinds"].get("keys", []):
                if b["referenced"] and k not in new["keys_sent"]:
                    new["keys_sent"].append(k)
            if b["kinds"].get("prompt") and b["text"] not in new["prompts"]:
                new["prompts"].append(b["text"])
        # prompts that the IDA stage saw in the binary but could not prove to reach the network (copy loops break data flow):
        # reported as UNVERIFIED prompts (plain, at least 40 characters, no format specifier, not a "[tag]" log line)
        for c in cands:
            t = c["text"]
            if c.get("prompt") and not c.get("reaches_network") and len(t) >= 40 and "%" not in t and not t.startswith("[") and t not in new["prompts"]:
                new["prompts"].append(t)
        r_old, w_old, _, _ = sc.score_sample(gt[s], summ)
        r_new, w_new, _, _ = sc.score_sample(gt[s], new)
        for k, v in zip(tot["old"], r_old["keys_sent"]):
            pass
        for i in range(3):
            tot["old"][i] += r_old["keys_sent"][i]
            tot["new"][i] += r_new["keys_sent"][i]
            ptot["old"][i] += r_old["prompts"][i]
            ptot["new"][i] += r_new["prompts"][i]
        rows.append("| %s | %s | %s | %s | %s | %s | %s |" % (s, "%d/%d/%d" % r_old["keys_sent"], "%d/%d/%d" % r_new["keys_sent"],
                    "%d/%d/%d" % r_old["prompts"], "%d/%d/%d" % r_new["prompts"], "yes" if w_old else "no", "yes" if w_new else "no"))
    md = ["# Static stage on the development samples S1-S15: IDA only vs IDA + blob decoders (v4)", "",
          "Cells are TP/FN/FP. 'works' = keys, endpoints and models all right.", "",
          "| Sample | keys IDA | keys v4 | prompts IDA | prompts v4 | works IDA | works v4 |", "|---|---|---|---|---|---|---|"] + rows
    md += ["", "**Keys sent, all 15 samples:** IDA TP/FN/FP = %d/%d/%d, v4 = %d/%d/%d." % (tuple(tot["old"]) + tuple(tot["new"])),
           "**Prompts, all 15 samples:** IDA %d/%d/%d, v4 = %d/%d/%d." % (tuple(ptot["old"]) + tuple(ptot["new"])),
           "", "Development set: the decoders were written and tuned while looking at S12-S15. This is NOT a held-out result."]
    out = os.path.join(ROOT, "results", "final", "static_v4_dev.md")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))


if __name__ == "__main__":
    main()
