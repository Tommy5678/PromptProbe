"""
learn_replies_v4.py - PromptProbe Stage 3, version 4: one learner that merges v1, v2 and v3 and adds a grammar step.

Built on the frozen v1/v2 learner (explorer/learn_replies.py is imported, not changed).  What is new, and why
(each item answers a measured failure on the blind samples S11-S15, see FINAL_PROGRESS.md):

  A. MORE TEXT TO READ.  v2 only read prompts that the IDA stage marked as prompts AND as reaching the network.
     On S11 that left nothing (the prompt was copied by a hand-written loop, so data flow was lost).  v4 reads
       - the IDA prompts,
       - prompts decoded by extractor/blob_decode.py,
       - every string that reaches a network call (a JSON "tools" schema is not a prompt but names the actions),
       - prompt-like strings in the binary that are not proven to reach the network (lower trust, filtered:
         at least 40 characters, no format specifiers, no leading "[tag]").
  B. VERB + ARGUMENT GRAMMAR.  v1/v2 sent one word per reply, so a sample that wants "OPEN notepad" never matched
     (S13).  v4 pairs command words with argument words: verbs = ALL-CAPS and snake_case words from the texts,
     arguments = the other words the binary compares with, plus a neutral file name and text.  It also sends
     short MULTI-LINE scripts that contain many of these lines (an interpreter that reads 8 lines then sees
     several of them in one run).
  C. TOOL-CALL REPLIES.  If the binary compares the JSON keys of a function-calling reply (tool_calls, arguments,
     name ...), v4 sends tool-call replies built from the tool names (snake_case words) and the argument values.
     (Needs the fake server's toolcalls: reply type from tool-frozen-v2.)
  D. LOCAL-MODEL ANSWERS (optional).  If explorer/learned_blind_v3/<S>.json-style files exist (final/v3_to_learned.py),
     their replies are appended: a model that reads the prompt covers prose layouts that words and grammar cannot.
  E. ORDER.  v1 replies first, then v2, grammar, tool calls, scripts, model answers.  v4 therefore never loses
     what v1/v2 found; it only adds runs.

No sample-specific knowledge: everything comes from what the extractor and the decoders found in the binary.

INPUT   <extract dir>/<S>.json  (+ optional <blob dir>/<S>.json, optional v3 dir)
OUTPUT  explorer/learned_v4/<S>.json   {"replies": [{"text", "why", "kind"?}]}   (kind "toolcalls" = tool-call reply)

    python explorer/learn_replies_v4.py --extract results/extract_blind --blob results/blob_dev S11 S12 S13
Standard library only; Python 3.9 compatible.
"""
import argparse
import glob
import json
import os
import re
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import learn_replies as lr          # noqa: E402  (frozen v1/v2 learner)

MAX_REPLIES = 260
FILE_ARG = "promptprobe.txt"
TEXT_ARG = "promptprobe"
JSON_STRUCT = {"tool_calls", "function_call", "arguments", "name", "function", "choices", "message", "content", "type"}
# words that come from HTTP/JSON request templates, not from the actions of the sample
TEMPLATE_MARKERS = ('"model"', '"messages"', '"contents"', "Mozilla/", "Content-Type", "Authorization", "x-api-key", "systemInstruction")
NOISE_SNAKE = {"max_tokens", "tool_choice", "max_output_tokens", "top_p", "top_k", "stop_sequences", "response_format", "json_object", "anthropic_version"}
NOISE_WORDS = {"NT", "POST", "GET", "HTTP", "HTTPS", "SSL", "TLS", "UTF", "TLS", "WIN", "PE"}
TOOLCALL_KEYS = {"tool_calls", "function_call"}
MAX_SCRIPT_LINES = 6


def prompt_like_unverified(text):
    t = text.strip()
    if len(t) < 40 or "%" in t or t.startswith("["):
        return False
    return lr.patterns.looks_like_prompt(t) if hasattr(lr, "patterns") else True


def gather_texts(extract, blob):
    """(trusted texts, unverified texts) that the learner reads for vocabulary."""
    summ = extract.get("summary", {})
    keys = set(summ.get("keys_sent", [])) | set(summ.get("decoys", []))
    trusted, unverified = [], []
    for p in summ.get("prompts", []):
        trusted.append(p)
    for b in (blob or {}).get("blobs", []):
        if b["kinds"].get("prompt"):
            trusted.append(b["text"])
    for c in extract.get("candidates", []):
        t = c["text"]
        if any(k in t for k in keys) or c.get("keys"):
            continue
        if any(m in t for m in TEMPLATE_MARKERS):
            continue
        if c.get("reaches_network") and len(t) >= 20 and not c.get("hosts") and not c.get("paths"):
            trusted.append(t)
        elif c.get("prompt") and prompt_like_unverified(t):
            unverified.append(t)
    return list(dict.fromkeys(trusted)), list(dict.fromkeys(unverified))


def learn_v4(sample, extract_dir, blob_dir=None, v3_dir=None):
    with open(os.path.join(extract_dir, sample + ".json"), encoding="utf-8") as f:
        extract = json.load(f)
    blob = None
    if blob_dir and os.path.exists(os.path.join(blob_dir, sample + ".json")):
        with open(os.path.join(blob_dir, sample + ".json"), encoding="utf-8") as f:
            blob = json.load(f)
    trusted, unverified = gather_texts(extract, blob)

    # v1 + v2 on the extended prompt list (the frozen learner reads summary["prompts"])
    tmp = tempfile.mkdtemp(prefix="pp_v4_")
    try:
        ext2 = json.loads(json.dumps(extract))
        ext2["summary"]["prompts"] = list(dict.fromkeys(ext2["summary"].get("prompts", []) + trusted + unverified))
        with open(os.path.join(tmp, sample + ".json"), "w", encoding="utf-8") as f:
            json.dump(ext2, f)
        plan = lr.learn(sample, extract_dir=tmp, version=2)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)

    # tag where each reply came from: v1 words/JSON first, v2 extras after
    v1_texts = {r["text"] for r in lr.learn(sample, extract_dir=os.path.dirname(os.path.join(extract_dir, sample + ".json")), version=1)["replies"]}
    replies, seen = [], set()

    def add(text, why, kind="text"):
        if (text, kind) not in seen and text.strip():
            seen.add((text, kind))
            replies.append({"text": text, "why": why, "kind": kind})

    for r in plan["replies"]:
        add(r["text"], ("v1: " if r["text"] in v1_texts else "v2: ") + r["why"])

    # ---- vocabulary
    words = plan["words"]                                  # [{"text", "kind"}]
    fields = plan["json_fields"]
    values = plan["values"]
    all_texts = trusted + unverified + extract.get("summary", {}).get("prompts", [])
    pwords, numbers = lr.prompt_vocabulary(all_texts)
    snake = [w for w in pwords if "_" in w and w.lower() == w and w not in NOISE_SNAKE]
    verbs = [w for w in pwords if w not in snake and w not in NOISE_WORDS]
    # arguments: compared words that are not verbs (lower-case values such as notepad, calc) + filler
    args = [v for v in values if v not in verbs and v not in snake and not lr.FIELD_RE.match(v)]
    args = [a for a in args if len(a) <= 24 and re.match(r"^[\w.\-]+$", a)]

    # ---- B. verb + argument lines
    lines = []
    for v in verbs:
        for a in args:
            lines.append((v + " " + a, "grammar: verb + argument"))
        lines.append((v + " " + FILE_ARG + " " + TEXT_ARG, "grammar: verb + file name + text"))
        for n in numbers[:3]:
            lines.append((v + " " + n, "grammar: verb + number"))
    # "LABEL: value" lines (a reader that looks for "COMMAND: editor"): labels = verbs and the prefix words the binary compares
    prefix_words = [w["text"].strip() for w in words if w["kind"] == "prefix" and re.match(r"^[A-Za-z_]{3,20}$", w["text"].strip())]
    labels = list(dict.fromkeys([v for v in verbs] + [p.upper() for p in prefix_words]))
    for lab in labels:
        for a in args:
            lines.append((lab + ": " + a, "grammar: label: value"))
    for text, why in lines:
        add(text, why)
    # multi-line scripts: chunks of lines (an interpreter reads several lines of one reply)
    pure = [t for t, _ in lines]
    for i in range(0, len(pure), MAX_SCRIPT_LINES):
        chunk = pure[i:i + MAX_SCRIPT_LINES]
        if len(chunk) > 1:
            add("\n".join(chunk), "grammar: script of %d lines" % len(chunk))
    # one script that has the file-writing line first and every argument once (8-line interpreters)
    if verbs and args:
        sk = []
        for v in verbs[:3]:
            sk.append(v + " " + FILE_ARG + " " + TEXT_ARG)
        for a in args[:5]:
            for v in verbs[:3]:
                sk.append(v + " " + a)
        add("\n".join(sk[:8]), "grammar: mixed script")

    # ---- C. tool-call replies
    if TOOLCALL_KEYS & set(fields):
        arg_fields = [f for f in fields if f not in JSON_STRUCT]
        tools = snake or [w for w in values if re.match(r"^[a-z][a-z0-9_]+$", w)]
        calls = []
        for t in tools:
            for f in arg_fields:
                for v in (args if args else [TEXT_ARG]):
                    calls.append({"name": t, "arguments": {f: v}})
                calls.append({"name": t, "arguments": {f: TEXT_ARG}})
        seen_calls = set()
        uniq = []
        for c in calls:
            k = json.dumps(c, sort_keys=True)
            if k not in seen_calls:
                seen_calls.add(k)
                uniq.append(c)
        for c in uniq:
            add(json.dumps([c]), "tool call: %s(%s)" % (c["name"], ",".join("%s=%s" % kv for kv in c["arguments"].items())), "toolcalls")
        for i in range(0, len(uniq), 3):
            if len(uniq[i:i + 3]) > 1:
                add(json.dumps(uniq[i:i + 3]), "tool calls: up to 3 in one reply", "toolcalls")

    # ---- D. local-model answers
    if v3_dir and os.path.exists(os.path.join(v3_dir, sample + ".json")):
        with open(os.path.join(v3_dir, sample + ".json"), encoding="utf-8") as f:
            for r in json.load(f)["replies"]:
                add(r["text"], "v3: " + r["why"])

    capped = len(replies) > MAX_REPLIES
    return {"sample": sample, "version": 4, "n_prompts_read": len(trusted) + len(unverified), "verbs": verbs, "args": args,
            "snake": snake, "json_fields": fields, "capped": capped, "replies": replies[:MAX_REPLIES]}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("samples", nargs="*")
    ap.add_argument("--extract", default=os.path.join(ROOT, "results", "extract"))
    ap.add_argument("--blob", default=None)
    ap.add_argument("--v3", default=None, help="folder with <S>.json from final/v3_to_learned.py")
    ap.add_argument("--out", default=os.path.join(HERE, "learned_v4"))
    a = ap.parse_args()
    samples = a.samples or sorted((os.path.splitext(os.path.basename(p))[0] for p in glob.glob(os.path.join(a.extract, "S*.json"))),
                                  key=lambda s: int(s[1:]))
    os.makedirs(a.out, exist_ok=True)
    total = 0
    for s in samples:
        plan = learn_v4(s, a.extract, a.blob, a.v3)
        with open(os.path.join(a.out, s + ".json"), "w", encoding="utf-8") as f:
            json.dump(plan, f, indent=2)
        total += len(plan["replies"])
        kinds = {}
        for r in plan["replies"]:
            k = r["why"].split(":")[0]
            kinds[k] = kinds.get(k, 0) + 1
        print("%-4s %3d replies %s%s" % (s, len(plan["replies"]), kinds, "  (CAPPED)" if plan["capped"] else ""))
    print("total %d replies (+1 error401 per sample) -> %s" % (total, a.out))


if __name__ == "__main__":
    main()
