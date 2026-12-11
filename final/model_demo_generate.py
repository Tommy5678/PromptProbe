"""model_demo_generate.py - MODEL-IN-THE-LOOP DEMO, step 1 (laptop): a local model answers each program's own conversation.

Design and predictions: FINAL_PROGRESS.md, tag model-demo-predictions (written before this script produced any answer).
  1. The messages each program really sent (the first logged request of its loop00 run in results/round8 or results/round9,
     with roles; Gemini's "model" role = assistant), unchanged.
  2. The same model and settings as the earlier v3 stage (final/v3_generate.py, whose chat() is reused): qwen2.5-coder:7b,
     temperature 0.7, seeds 6747.., at most 300 tokens.  5 answers per program.  No hand edits.
  3. Every answer is checked with loop_learn.is_safe (no absolute path outside C:\\promptprobe_out).  The answers only go to
     the harmless stand-ins (they parse, never execute) in the VM; they are never sent to a real sample.
Output: results/model_demo/answers/<program>.jsonl (every answer) and final/model_demo/replies.json for the VM runner
(run_model_demo.py): {"S51": [{"name": "model_0", "lines": ["b64:..."]}, ...], ...}.
    python final/model_demo_generate.py
"""
import base64
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import loop_learn                                          # noqa: E402  (is_safe)
import v3_generate                                         # noqa: E402  (chat(): the earlier v3 call, unchanged)

MODEL, TEMPERATURE, SEED, N, NUM_PREDICT = "qwen2.5-coder:7b", 0.7, 6747, 5, 300
PROGRAMS = [("round8", "S46"), ("round8", "S48"), ("round8", "S49"), ("round9", "S51"), ("round9", "S52"),
            ("round9", "S53"), ("round8", "B20"), ("round9", "B22")]
ROLES = {"system": "system", "user": "user", "inputs": "user", "assistant": "assistant", "model": "assistant"}


def messages(folder, prog):
    path = os.path.join(ROOT, "results", folder, prog, "runs_detail.jsonl")
    for line in open(path, encoding="utf-8"):
        r = json.loads(line)
        if r["run"] != "loop00":
            continue
        for q in r["requests"]:
            if q.get("prompts"):
                out = []
                for p in q["prompts"]:
                    m = re.match(r"\[(\w+)\] ?(.*)\Z", p, re.S)
                    if m and m.group(1).lower() in ROLES:
                        out.append({"role": ROLES[m.group(1).lower()], "content": m.group(2)})
                return out
    raise SystemExit("no loop00 request for %s" % prog)


def main():
    outdir = os.path.join(ROOT, "results", "model_demo", "answers")
    os.makedirs(outdir, exist_ok=True)
    v3_generate.chat(MODEL, [{"role": "user", "content": "Say OK."}], 0, 1, 5)
    replies = {}
    for folder, prog in PROGRAMS:
        msgs = messages(folder, prog)
        path = os.path.join(outdir, prog + ".jsonl")
        recs = []
        if os.path.exists(path):
            recs = [json.loads(l) for l in open(path, encoding="utf-8") if l.strip()]
        for i in range(len(recs), N):
            t0 = time.time()
            res = v3_generate.chat(MODEL, msgs, TEMPERATURE, SEED + i, NUM_PREDICT)
            text = res["message"]["content"]
            rec = {"program": prog, "i": i, "model": MODEL, "temperature": TEMPERATURE, "seed": SEED + i, "reply": text,
                   "safe": loop_learn.is_safe(text), "seconds": round(time.time() - t0, 1),
                   "cut_off": res.get("done_reason") == "length", "messages_sent": len(msgs)}
            with open(path, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            recs.append(rec)
        replies[prog] = [{"name": "model_%d" % r["i"],
                          "lines": ["b64:" + base64.b64encode(r["reply"].encode("utf-8")).decode("ascii")]}
                         for r in recs if r["safe"]]
        print("%-4s %d answers (%d safe), %d messages in" % (prog, len(recs), len(replies[prog]), len(msgs)))
    v3_generate.chat(MODEL, [{"role": "user", "content": "."}], 0, 1, 1, keep_alive=0)   # unload
    os.makedirs(os.path.join(HERE, "model_demo"), exist_ok=True)
    with open(os.path.join(HERE, "model_demo", "replies.json"), "w", encoding="utf-8") as f:
        json.dump(replies, f, indent=1)
    print("wrote final/model_demo/replies.json")


if __name__ == "__main__":
    main()
