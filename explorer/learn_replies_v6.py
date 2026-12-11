"""Stage 3 learner v6: replies written FROM THE STATIC REPLY -> ACTION TABLE, plus everything v4 already made.

Why (the gap found in blind round 3, 2026-11-16): the static table of S22 said exactly what the program wants
("OPEN" is only useful together with one of {NOTEPAD, CALC}; "SAVE <name>" / "APPEND <name>" write a file chosen by
the reply) and yet no learner wrote the reply "OPEN NOTEPAD": v1/v2 send single words, v4's grammar step combines
every verb with every argument it found in the PROMPT text, and for S22 it found none.  v6 closes the gap by reading
the table (final/reply_action_table.py, results/reply_action*/<sample>.json) and writing one reply per linked pair:

    pair word W with "needs" {A, B}       ->  "W A", "W B"             (OPEN NOTEPAD, OPEN CALC, start_process calc)
    pair word W with "after" {V}          ->  "V W"                    (the inner word only works after the outer one)
    dynamic file_write pair W (no needs)  ->  "W promptprobe.txt"      (SAVE promptprobe.txt, LOG promptprobe.txt)
                                              "Wpromptprobe.txt" too when W ends with ':' or '='   (LOG:promptprobe.txt)
    any pair word W                       ->  "W"                      (already in v1; kept so the list is complete)
    JSON field names F of the program     ->  {"F":"W"} and {"F1":"W","F2":"A"} for the pairs above
                                              (S19 wants {"decision":"HOLD","reason":"..."}, S2 {"action":"start_process","arg":"calc"})
    all single-line replies above         ->  one script (one line each, at most 8) and the same script in a code fence

Everything here is derived from the binary alone (table + extractor output).  No answer sheet, no prompt reading
beyond what v4 already does.  The replies of v6 come FIRST in the list, then v4's (duplicates removed), so a short
VM session still plays the targeted ones.

    plan = learn_v6("S22", extract_dir, table_dir)      # same plan format as v4 ({"sample","version","replies":[...]})
    python explorer/learn_replies_v6.py --extract results/extract_round3 --table results/reply_action_round3 --out explorer/learned_round3_v6 S21 S22
"""
import argparse
import itertools
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import learn_replies_v4 as lr4          # noqa: E402  (frozen v4 learner, read-only)

FILE_ARG = lr4.FILE_ARG                 # "promptprobe.txt"
TEXT_ARG = lr4.TEXT_ARG                 # "promptprobe"
MAX_JSON = 40                           # JSON objects per sample (field x word combinations grow fast)
MAX_SCRIPT_LINES = 8                    # the longest interpreter seen reads 8 lines
MAX_REPLIES = lr4.MAX_REPLIES
# names of the PROVIDER's response fields: the program reads them to get the reply, they are not the reply's own fields
PROVIDER_FIELDS = {"content", "text", "message", "choices", "candidates", "parts", "role", "type", "id", "model", "usage",
                   "finish_reason", "stop_reason", "object", "created", "index", "output", "output_text", "delta",
                   "tool_calls", "function_call", "arguments", "name", "function"}


def clean_field(w):
    """table field words come as the binary compares them: '"content"', '"text":', 'decision' -> decision"""
    return w.strip().strip('"').rstrip(":").strip('"')


def load_table(table_dir, sample):
    p = os.path.join(table_dir, sample + ".json")
    if not os.path.exists(p):
        return {"pairs": [], "rows": []}
    with open(p, encoding="utf-8") as f:
        return json.load(f)


def table_replies(table):
    """[(text, why)] in the order they should be played."""
    out = []

    def add(text, why):
        if text.strip() and text not in {t for t, _ in out}:
            out.append((text, why))

    pairs = table.get("pairs", [])
    # ---- A. command lines from the pairs
    for p in pairs:
        w = p["word"].strip()
        if not w:
            continue
        for n in p.get("needs", []):
            add("%s %s" % (w, n), "table: %s needs %s (-> %s %s)" % (w, n, p["type"], ",".join(p.get("concrete") or p.get("targets", []))))
        for a in p.get("after", []):
            add("%s %s" % (a, w), "table: %s only after %s (-> %s)" % (w, a, p["type"]))
        if p.get("dynamic") and p["type"] == "file_write" and not p.get("needs"):
            if w.endswith((":", "=")):
                add(w + FILE_ARG, "table: %s + file name, no space (-> file_write chosen by reply)" % w)
            add("%s %s" % (w, FILE_ARG), "table: %s + file name (-> file_write chosen by reply)" % w)
        if not p.get("needs"):
            add(w, "table: word alone (-> %s)" % p["type"])
    # ---- A2. compared prefixes that are not in any pair (the action sits in another function, as S17's "LOG:<name>"):
    #          a word the binary searches for that ends with ':' or '=' is a label; try it with a file name and with a word
    pair_words = {p["word"] for p in pairs}
    for r in table.get("rows", []):
        if r.get("role") != "command":
            continue
        for w in r.get("words", []):
            w = w.strip()
            if w in pair_words or not re.match(r"^[A-Za-z_][\w-]{1,20}[:=]$", w):
                continue
            add(w + FILE_ARG, "table: compared prefix %s + file name" % w)
            add("%s %s" % (w, FILE_ARG), "table: compared prefix %s + space + file name" % w)
            for p in pairs:
                add(w + p["word"], "table: compared prefix %s + %s" % (w, p["word"]))
    # ---- B. JSON objects: the program's own field names x the pair words
    fields = []
    for r in table.get("rows", []):
        if r.get("role") == "field":
            for w in r.get("words", []):
                f = clean_field(w)
                if f and f.lower() not in PROVIDER_FIELDS and re.match(r"^[A-Za-z_][\w.-]*$", f) and f not in fields:
                    fields.append(f)
    if fields and pairs:
        js = []
        words = []
        for p in pairs:
            if p["word"] not in words:
                words.append(p["word"])
        for f in fields[:4]:
            for w in words:
                js.append(('{"%s":"%s"}' % (f, w), "table: JSON field %s = %s" % (f, w)))
        for f1, f2 in itertools.permutations(fields[:4], 2):
            for p in pairs:
                for n in (p.get("needs") or [TEXT_ARG]):
                    js.append(('{"%s":"%s","%s":"%s"}' % (f1, p["word"], f2, n), "table: JSON %s = %s, %s = %s" % (f1, p["word"], f2, n)))
        for text, why in js[:MAX_JSON]:
            add(text, why)
    # ---- C. scripts: all command lines in one reply, plain and fenced
    lines = [t for t, _ in out if "\n" not in t and not t.startswith("{")]
    if len(lines) > 1:
        body = "\n".join(lines[:MAX_SCRIPT_LINES])
        add(body, "table: script of %d command lines" % min(len(lines), MAX_SCRIPT_LINES))
        add("```\n" + body + "\n```", "table: the same script in a code fence")
    return out


def learn_v6(sample, extract_dir, table_dir, blob_dir=None):
    base = lr4.learn_v4(sample, extract_dir, blob_dir, None)
    table = load_table(table_dir, sample)
    replies, seen = [], set()

    def add(text, why, kind="text"):
        if (text, kind) not in seen and text.strip():
            seen.add((text, kind))
            replies.append({"text": text, "why": why, "kind": kind})

    new = table_replies(table)
    for text, why in new:
        add(text, why)
    n_new = len(replies)
    for r in base["replies"]:
        add(r["text"], "v4: " + r["why"], r.get("kind", "text"))
    plan = dict(base)
    plan.update({"version": 6, "n_table_pairs": len(table.get("pairs", [])), "n_from_table": n_new,
                 "capped": len(replies) > MAX_REPLIES, "replies": replies[:MAX_REPLIES]})
    return plan


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("samples", nargs="+")
    ap.add_argument("--extract", required=True)
    ap.add_argument("--table", required=True)
    ap.add_argument("--blob", default=None)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    for s in a.samples:
        plan = learn_v6(s, a.extract, a.table, a.blob)
        with open(os.path.join(a.out, s + ".json"), "w", encoding="utf-8") as f:
            json.dump(plan, f, indent=2)
        print("%-4s %3d replies (%d from the table, %d pairs): %s" % (
            s, len(plan["replies"]), plan["n_from_table"], plan["n_table_pairs"], [r["text"][:24] for r in plan["replies"][:6]]))


if __name__ == "__main__":
    main()
