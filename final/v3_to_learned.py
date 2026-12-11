"""Stage 3 v3, step 3: turn the local model's answers into reply files for the VM.

For every sample: take the answers of one or more v3 folders (results/final/v3_blind/<model>_t<temp>/S*.jsonl),
keep every DISTINCT answer once (the exact text, line breaks included), remember how often the model said it,
and write  explorer/learned_blind_v3/S*.json  in the same format as the v1/v2 files:
    {"sample", "version": 3, "replies": [{"text", "why"}]}
Most frequent answers come first; at most --max per sample (default 40).  Empty answers are dropped.
Replies with line breaks are sent by run_all.py as b64: lines (tool-frozen-v2).

    python final/v3_to_learned.py results/final/v3_blind/qwen2.5-coder_7b_t0.7 results/final/v3_blind/qwen2.5-coder_7b_ctx_t0.7
"""
import argparse
import collections
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("folders", nargs="+", help="folders with S*.jsonl written by v3_generate.py / v3_context.py")
    ap.add_argument("--out", default=os.path.join(ROOT, "explorer", "learned_blind_v3"))
    ap.add_argument("--max", type=int, default=40, help="most replies per sample")
    ap.add_argument("--samples", default="S11,S12,S13,S14")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    total = 0
    for s in args.samples.split(","):
        counts, n_answers = collections.Counter(), 0
        for folder in args.folders:
            path = os.path.join(folder, s + ".jsonl")
            if not os.path.exists(path):
                continue
            with open(path, encoding="utf-8") as f:
                for line in f:
                    if line.strip():
                        n_answers += 1
                        text = json.loads(line)["reply"]
                        if text.strip():
                            counts[text] += 1
        ranked = counts.most_common(args.max)
        replies = [{"text": t, "why": "local model answer, seen %d of %d times" % (c, n_answers)} for t, c in ranked]
        plan = {"sample": s, "version": 3, "source_folders": [os.path.relpath(p, ROOT) for p in args.folders],
                "n_answers": n_answers, "n_distinct": len(counts), "capped": len(counts) > args.max, "replies": replies}
        with open(os.path.join(args.out, s + ".json"), "w", encoding="utf-8") as f:
            json.dump(plan, f, indent=2, ensure_ascii=False)
        total += len(replies)
        print("%-3s %3d answers, %3d distinct, %3d replies written%s, with line breaks: %d" % (
            s, n_answers, len(counts), len(replies), " (CAPPED)" if plan["capped"] else "",
            sum("\n" in r["text"] for r in replies)))
    print("total %d replies (+1 error401 per sample) -> %s" % (total, os.path.relpath(args.out, ROOT)))


if __name__ == "__main__":
    main()
