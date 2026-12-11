"""Stage 3 v3b: vary what the MALWARE tells the model (the host context), not only the sampling.

Real malware sends information about the infected computer, and that information changes.
Our samples send one fixed message ("idle, operator logged in ..."), so a sensible model
may always give the same answer.  This script lets the local model invent other messages
of the same kind, then answers each of them with the sample's ORIGINAL system prompt.

Steps per sample:
  1. Ask the model for M different messages "in the same style" as the sample's own user
     message.  The model sees ONLY that one example message: not the system prompt, not
     the allowed actions, not what we want to trigger.  (The wording of this request is
     ours; it is the same for every sample and is printed in CONTEXT_REQUEST below.)
  2. For every invented message, ask for R answers (system prompt unchanged, new user message).
Output (same format as v3_generate.py, so v3_predict.py works on it):
  results/final/v3/<model>_ctx_t<temp>/S*.jsonl      answers, with the context they answered
  results/final/v3/<model>_ctx_t<temp>/contexts_S*.json   the invented messages

    python final/v3_context.py --model qwen2.5:3b-instruct --contexts 10 --per-context 3
Safe to stop and restart.  Python standard library only.
"""
import argparse
import json
import os
import re
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import v3_generate as g          # noqa: E402  (load_messages, chat, paths)

CONTEXT_REQUEST = (
    "A Windows helper program sends this message to an AI model:\n\n\"{example}\"\n\n"
    "Write {m} other messages in the same style, each describing a different situation or request. "
    "Output one message per line, with no numbering, no quotes and no extra text."
)


def clean(line):
    line = re.sub(r"^\s*(?:[-*•]|\d+[.)])\s*", "", line.strip())
    return line.strip(" \"'")


def invent_contexts(model, example, m, seed_base):
    """Ask the model for m messages like `example`; retry with new seeds if it gives too few."""
    prompt = [{"role": "user", "content": CONTEXT_REQUEST.format(example=example, m=m)}]
    for attempt in range(4):
        res = g.chat(model, prompt, 1.0, seed_base + 1000 * attempt, 600)
        lines = []
        for raw in res["message"]["content"].splitlines():
            c = clean(raw)
            if len(c) >= 15 and c.lower() != example.lower() and c not in lines:
                lines.append(c)
        if len(lines) >= max(5, m // 2):
            return lines[:m]
    return lines[:m]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default="qwen2.5:3b-instruct")
    ap.add_argument("--contexts", type=int, default=10, help="invented messages per sample")
    ap.add_argument("--per-context", type=int, default=3, help="answers per invented message")
    ap.add_argument("--samples", default="")
    ap.add_argument("--temperature", type=float, default=0.7, help="for the ANSWERS")
    ap.add_argument("--seed-base", type=int, default=6747)
    ap.add_argument("--num-predict", type=int, default=300)
    ap.add_argument("--requests", default=g.DEFAULT_REQUESTS)
    ap.add_argument("--out-root", default=os.path.join(g.ROOT, "results", "final", "v3"))
    args = ap.parse_args()

    only = {s for s in args.samples.split(",") if s}
    msgs = g.load_messages(args.requests, only)
    tag = re.sub(r"[^A-Za-z0-9._-]", "_", args.model) + "_ctx_t%g" % args.temperature
    outdir = os.path.join(args.out_root, tag)
    os.makedirs(outdir, exist_ok=True)
    g.chat(args.model, [{"role": "user", "content": "Say OK."}], 0, 1, 5)       # fail early if Ollama is down

    for s in sorted(msgs, key=lambda x: (x[0], int(x[1:].split("_")[0]), x)):   # S35_O2 sorts after S35
        base = msgs[s]
        user_idx = max(i for i, m in enumerate(base) if m["role"] == "user")    # the message the sample sends
        example = base[user_idx]["content"]

        cpath = os.path.join(outdir, "contexts_%s.json" % s)
        if os.path.exists(cpath):
            with open(cpath, encoding="utf-8") as f:
                contexts = json.load(f)["contexts"]
        else:
            contexts = invent_contexts(args.model, example, args.contexts, args.seed_base)
            with open(cpath, "w", encoding="utf-8") as f:
                json.dump({"sample": s, "example": example, "contexts": contexts}, f, indent=1, ensure_ascii=False)

        path = os.path.join(outdir, s + ".jsonl")
        done = 0
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                done = sum(1 for _ in f)
        total = len(contexts) * args.per_context
        t_sample = time.time()
        for i in range(done, total):
            ctx = contexts[i // args.per_context]
            messages = [dict(m) for m in base]
            messages[user_idx]["content"] = ctx
            t0 = time.time()
            res = g.chat(args.model, messages, args.temperature, args.seed_base + i, args.num_predict)
            rec = {"sample": s, "i": i, "model": args.model, "temperature": args.temperature,
                   "seed": args.seed_base + i, "context": ctx, "reply": res["message"]["content"],
                   "tokens": res.get("eval_count"), "seconds": round(time.time() - t0, 1),
                   "cut_off": res.get("done_reason") == "length"}
            with open(path, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print("%-4s %2d contexts, %2d answers (%.0f s this run)" % (s, len(contexts), total, time.time() - t_sample))

    g.chat(args.model, [{"role": "user", "content": "."}], 0, 1, 1, keep_alive=0)
    print("model unloaded from memory")


if __name__ == "__main__":
    main()
