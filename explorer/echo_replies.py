"""
echo_replies.py - Stage 3 (tool v5): replies BUILT FROM THE REQUEST, for programs that ask the model to repeat a per-run value.

Why: some programs put a fresh random value into the prompt ("Tag=%s. Situation: ...") and accept only a reply that repeats it
(plus a code).  No fixed reply can do that, whatever the learner knows (S20).  The fake server can build such a reply from the
request itself (script line  echo:<regex>||<template>, tool-frozen-v5).  This learner decides WHEN that is worth trying, from
the static extractor output only (no run, no answer sheet):

  1. a prompt text of the program contains a runtime-filled, labelled value:  <Label>=%s   (the label is the handle)
  2. the same prompt texts mention single digits (e.g. "one digit: 1, 2, or 3")

For every such label L it writes replies  <value>,  <value><d>  and  <value> <d>  for the digits d found (at most 5).
Programs without such a value get no reply from this learner (so it adds nothing to them).

Input:  <extract dir>/<S>.json      Output:  <out dir>/<S>.json  in the usual learned format, each reply with  "kind": "echo"
and  "text": "<regex>||<template>"  (run_all.py writes it as an echo: script line).

    python explorer/echo_replies.py --extract results/extract_heldout S20
    python explorer/echo_replies.py --selftest
"""
import argparse
import json
import os
import re

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
LABEL_RE = re.compile(r"\b([A-Za-z][A-Za-z0-9_]{0,14})=%s")
DIGIT_RE = re.compile(r"(?<![A-Za-z0-9%])([0-9])(?![A-Za-z0-9])")
MAX_DIGITS = 5


def prompt_texts(extract):
    """Texts of the program that look like prompt text (reported prompts and prompt-flagged candidates)."""
    out = list(extract.get("summary", {}).get("prompts", []))
    out += [c["text"] for c in extract.get("candidates", []) if c.get("prompt")]
    seen, uniq = set(), []
    for t in out:
        if t not in seen:
            seen.add(t)
            uniq.append(t)
    return uniq


def learn_echo(sample, extract):
    texts = prompt_texts(extract)
    labels, digits = [], []
    for t in texts:
        for m in LABEL_RE.finditer(t):
            if m.group(1) not in labels:
                labels.append(m.group(1))
        if "%s" not in t:                       # numbers inside the label template are not codes
            for m in DIGIT_RE.finditer(t):
                if m.group(1) not in digits:
                    digits.append(m.group(1))
    digits = digits[:MAX_DIGITS]
    replies = []
    for label in labels:
        rx = "%s=([A-Za-z0-9_\\-]+)" % re.escape(label)
        why = "repeat the per-run value of '%s=%%s' from the prompt" % label
        replies.append({"text": rx + "||\\g<1>", "kind": "echo", "why": why})
        for d in digits:
            replies.append({"text": rx + "||\\g<1>" + d, "kind": "echo", "why": why + " + digit " + d})
        for d in digits:
            replies.append({"text": rx + "||\\g<1> " + d, "kind": "echo", "why": why + " + space + digit " + d})
    return {"sample": sample, "version": 5, "kind": "echo", "labels": labels, "digits": digits,
            "n_prompt_texts": len(texts), "replies": replies}


def selftest():
    ex = {"summary": {"prompts": ["Reply with that exact tag, unchanged, immediately followed by one digit: ",
                                  "1, 2, or 3, and nothing else.", "Tag=%s. Situation: all fine. Choose the code."]},
          "candidates": []}
    plan = learn_echo("T", ex)
    assert plan["labels"] == ["Tag"] and plan["digits"] == ["1", "2", "3"], plan
    assert len(plan["replies"]) == 1 + 3 + 3
    rx, tmpl = plan["replies"][2]["text"].split("||")
    m = re.search(rx, "Tag=QX7B. Situation: all fine.")
    assert m and m.expand(tmpl) == "QX7B2", (rx, tmpl)
    assert learn_echo("T", {"summary": {"prompts": ["You are a helpful assistant. Name: %s"]}, "candidates": []})["replies"] == []
    print("selftest OK")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("samples", nargs="*")
    ap.add_argument("--extract", default=os.path.join(ROOT, "results", "extract"))
    ap.add_argument("--out", default=os.path.join(HERE, "learned_echo"))
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args()
    if a.selftest:
        selftest()
        return
    os.makedirs(a.out, exist_ok=True)
    for s in a.samples:
        with open(os.path.join(a.extract, s + ".json"), encoding="utf-8") as f:
            plan = learn_echo(s, json.load(f))
        with open(os.path.join(a.out, s + ".json"), "w", encoding="utf-8") as f:
            json.dump(plan, f, indent=2)
        print("%-4s labels=%s digits=%s -> %d echo repl%s" % (s, plan["labels"], plan["digits"], len(plan["replies"]),
                                                                  "y" if len(plan["replies"]) == 1 else "ies"))


if __name__ == "__main__":
    main()
