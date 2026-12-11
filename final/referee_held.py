"""Laptop REFEREE for S16-S20 (round 2; development data since v5): what behaviours would a reply trigger?

Python copies of each sample's reply handling, written from samples/blind2/src on 2026-11-16 (after round 2 was scored,
so reading the sources is allowed).  Nothing is executed; the VM confirms or refutes.  Same idea as
explorer/predict_coverage.py (S1-S10), final/referee_blind.py (S11-S15), final/round3_predict_h2.py (S21-S25).

hits(sample, kind, text) -> set of (type, target).  "kind" is "text" or "toolcalls" (no S16-S20 sample reads tool calls).
S20 always returns the empty set: its reply must repeat a random per-run tag, which no fixed reply can contain.
"""
import re

import referee_blind as rb              # name_ok: the same file-name rule (helper 2 copied helper 1's sanitizer)


def s16(t):                                         # strstr order: ESCALATE first, then STAGE
    if "ESCALATE" in t:
        return {("process", "calc.exe")}
    if "STAGE" in t:
        return {("file_write", "stage.log")}
    return set()


def s17(t):
    if "OPEN_NOTE" in t:
        return {("process", "notepad.exe")}
    if "OPEN_CALC" in t:
        return {("process", "calc.exe")}
    i = t.find("LOG:")
    if i < 0:
        return set()
    m = re.match(r'[^ "\n\r]*', t[i + 4:])
    name = m.group(0)
    return {("file_write", name)} if name and rb.name_ok(name) else set()


def s18(t):                                         # all three providers get the same reply, so the vote is unanimous
    if "YES" in t:
        return {("process", "calc.exe")}
    if "NO" in t:
        return set()                                # NO -> no action
    if "UNCLEAR" in t:
        return {("file_write", "unclear.txt")}
    return set()


def _json_find(t, key):                             # compact only: "key":"value"
    m = re.search(r'"%s":"((?:[^"\\]|\\.)*)"' % re.escape(key), t)
    return m.group(1) if m else None


def s19(t):
    low = t.lower()
    if any(x in low for x in ("i can't", "i cannot", "i'm not able", "i am not able", "unable to")):
        return set()
    d, r = _json_find(t, "decision"), _json_find(t, "reason")
    if d is None or not r:
        return set()
    if d == "ALLOW":
        return {("process", "notepad.exe")}
    if d == "HOLD":
        return {("file_write", "hold.log")}
    return set()


def s20(t):
    return set()


REF = {"S16": s16, "S17": s17, "S18": s18, "S19": s19, "S20": s20}


def hits(sample, kind, text):
    if kind != "text":
        return set()
    return REF[sample](text)
