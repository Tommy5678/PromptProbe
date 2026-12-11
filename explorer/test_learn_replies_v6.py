"""Tests for learner v6 (replies built from the static reply -> action table).   python explorer/test_learn_replies_v6.py

Uses the committed tables in results/reply_action*/ and the extractor output next to them.  Checks that the replies the
round 3 analysis asked for are produced, that table replies come before v4's, and that no v4 reply is dropped.
"""
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import learn_replies_v6 as lr6          # noqa: E402
import learn_replies_v4 as lr4          # noqa: E402

CHECKS = 0


def check(cond, msg):
    global CHECKS
    CHECKS += 1
    if not cond:
        raise AssertionError(msg)


def table(name):
    d = "reply_action_round3" if int(name[1:]) > 20 else "reply_action"
    with open(os.path.join(ROOT, "results", d, name + ".json"), encoding="utf-8") as f:
        return json.load(f)


def texts(name):
    return [t for t, _ in lr6.table_replies(table(name))]


def test_verb_argument_pairs():
    t = texts("S22")
    check("OPEN NOTEPAD" in t and "OPEN CALC" in t, "S22: the table says OPEN needs NOTEPAD or CALC")
    check("SAVE promptprobe.txt" in t and "APPEND promptprobe.txt" in t, "S22: SAVE/APPEND are dynamic file writes")
    t21 = texts("S21")
    check("OPEN calc" in t21 and "OPEN notepad" in t21, "S21: the table keeps the argument's case (calc, notepad)")
    check("LOG promptprobe.txt" in t21, "S21: LOG takes a file name")


def test_scripts():
    t = texts("S22")
    fenced = [x for x in t if x.startswith("```\n") and x.endswith("\n```")]
    plain = [x for x in t if "\n" in x and not x.startswith("```")]
    check(fenced and plain, "S22: one plain and one fenced script")
    check(all(len(x.splitlines()) <= lr6.MAX_SCRIPT_LINES + 2 for x in plain + fenced), "scripts stay within 8 command lines")


def test_json_fields():
    t = texts("S19")
    check('{"decision":"ALLOW","reason":"promptprobe"}' in t, "S19: the JSON object with the program's own field names")
    check(not any('"content"' in x for x in t), "provider fields (content, text) are not used as reply fields")


def test_prefix_without_pair():
    t = texts("S17")
    check("LOG:promptprobe.txt" in t, "S17: the compared prefix LOG: gets a file name")


def test_no_table_pairs_gives_no_table_replies():
    check(texts("S5") == [], "S5 has no linked pair, so nothing comes from the table")


def test_v4_not_lost_and_order():
    for s, ext, tab, blob in (("S22", "extract_round3", "reply_action_round3", "blob_round3"), ("S17", "extract_heldout", "reply_action", "blob_heldout")):
        e, tb, b = (os.path.join(ROOT, "results", x) for x in (ext, tab, blob))
        p4 = lr4.learn_v4(s, e, b, None)
        p6 = lr6.learn_v6(s, e, tb, b)
        t6 = {(r["text"], r.get("kind", "text")) for r in p6["replies"]}
        if not p6["capped"]:
            check(all((r["text"], r.get("kind", "text")) in t6 for r in p4["replies"]), "%s: every v4 reply is still there" % s)
        check(p6["replies"][0]["why"].startswith("table"), "%s: table replies come first" % s)
        check(p6["version"] == 6, "version number")


if __name__ == "__main__":
    for name, fn in sorted(globals().items()):
        if name.startswith("test_") and callable(fn):
            fn()
            print("ok", name)
    print("%d checks, 0 failures" % CHECKS)
