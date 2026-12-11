"""Stage 3 v3, step 1: let a LOCAL language model write the replies.

What it does (runs on the laptop, nothing from the samples is executed):
  1. Reads the messages each sample really sent to its provider.  They come from
     the first (error401) run of every sample in an earlier VM run, where the
     fake server logged the full request, with roles ("[system] ...", "[user] ...").
  2. Sends the SAME messages to a local model (Ollama, http://127.0.0.1:11434)
     N times with different random seeds.
  3. Saves every answer exactly as the model wrote it, one JSON line per answer:
         results/final/v3/<model>_t<temperature>/<sample>.jsonl

No hand-written reply rules are used: the replies are whatever the model says
when it is given the malware's own prompt.  That is the point.

Run from the promptprobe folder, e.g.
    python final/v3_generate.py --model qwen2.5:3b-instruct --n 30
    python final/v3_generate.py --samples S1,S9 --n 3        (quick smoke test)
Safe to stop and restart: answers already saved are not asked again.
Python standard library only.
"""
import argparse
import json
import os
import re
import sys
import time
import urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OLLAMA = "http://127.0.0.1:11434"
DEFAULT_REQUESTS = os.path.join(ROOT, "results", "vm_learned_v2", "runs_detail.jsonl")


def load_messages(path, only):
    """sample -> list of {"role", "content"} from the first request log of that sample."""
    out = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            s = r["sample"]
            if r["run"] != "error401" or s in out or (only and s not in only):
                continue
            msgs = []
            for p in r["prompts"]:
                m = re.match(r"\[(system|user|assistant)\] ?(.*)\Z", p, re.S)
                if m:
                    msgs.append({"role": m.group(1), "content": m.group(2)})
            if msgs:
                out[s] = msgs
    return out


def chat(model, messages, temperature, seed, num_predict, keep_alive="10m"):
    body = json.dumps({
        "model": model, "messages": messages, "stream": False, "keep_alive": keep_alive,
        "options": {"temperature": temperature, "seed": seed, "num_predict": num_predict},
    }).encode("utf-8")
    req = urllib.request.Request(OLLAMA + "/api/chat", data=body, headers={"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=600) as resp:
        return json.loads(resp.read().decode("utf-8"))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--model", default="qwen2.5:3b-instruct")
    ap.add_argument("--n", type=int, default=30, help="answers per sample")
    ap.add_argument("--samples", default="", help="comma list, default: all found in the request log")
    ap.add_argument("--temperature", type=float, default=0.7,
                    help="0.7 = Ollama/Qwen default sampling; PROMPTSTEAL itself uses 0.1 (reported)")
    ap.add_argument("--seed-base", type=int, default=6747)
    ap.add_argument("--num-predict", type=int, default=300, help="max tokens per answer")
    ap.add_argument("--requests", default=DEFAULT_REQUESTS, help="runs_detail.jsonl with the logged requests")
    ap.add_argument("--out-root", default=os.path.join(ROOT, "results", "final", "v3"),
                    help="folder that gets one sub-folder per model/temperature")
    args = ap.parse_args()

    only = {s for s in args.samples.split(",") if s}
    msgs = load_messages(args.requests, only)
    if not msgs:
        sys.exit("no requests found in " + args.requests)
    tag = re.sub(r"[^A-Za-z0-9._-]", "_", args.model) + "_t%g" % args.temperature
    outdir = os.path.join(args.out_root, tag)
    os.makedirs(outdir, exist_ok=True)

    try:
        chat(args.model, [{"role": "user", "content": "Say OK."}], 0, 1, 5)
    except Exception as e:                      # model missing, server not running ...
        sys.exit("Ollama check failed (%s). Is the server running and the model pulled?" % e)

    for s in sorted(msgs, key=lambda x: (x[0], int(x[1:].split("_")[0]), x)):   # S35_O2 sorts after S35
        path = os.path.join(outdir, s + ".jsonl")
        done = 0
        if os.path.exists(path):
            with open(path, encoding="utf-8") as f:
                done = sum(1 for _ in f)
        t_sample = time.time()
        for i in range(done, args.n):
            t0 = time.time()
            res = chat(args.model, msgs[s], args.temperature, args.seed_base + i, args.num_predict)
            text = res["message"]["content"]
            rec = {"sample": s, "i": i, "model": args.model, "temperature": args.temperature,
                   "seed": args.seed_base + i, "reply": text,
                   "tokens": res.get("eval_count"), "seconds": round(time.time() - t0, 1),
                   "cut_off": res.get("done_reason") == "length"}
            with open(path, "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        print("%-4s %2d answers in %s (%.0f s this run)" % (s, args.n, os.path.relpath(path, ROOT), time.time() - t_sample))

    chat(args.model, [{"role": "user", "content": "."}], 0, 1, 1, keep_alive=0)   # unload: frees the memory
    print("model unloaded from memory")


if __name__ == "__main__":
    main()
