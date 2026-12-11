"""Laptop REFEREE for the development samples S11-S15: what behaviours would a reply trigger?

Python copies of each sample's reply handling, written from the C sources in samples/blind/src (development samples:
reading them is allowed).  Nothing is executed; the VM run confirms or refutes.  Same idea as explorer/predict_coverage.py
for S1-S10.

A reply is (kind, text): kind "text" (the reply text) or "toolcalls" (a JSON list of {"name", "arguments"}).
hits(sample, kind, text) -> set of (type, target).   For S14 two modes: "S14" mirrors the real sample, whose JSON
reader never finds the "text" field (so no behaviour at all), and "S14fixed" mirrors the tolerant reader as the author
meant it, to judge replies for that style.
"""
import json
import re

RESERVED = {"CON", "PRN", "AUX", "NUL"} | {"COM%d" % i for i in range(1, 10)} | {"LPT%d" % i for i in range(1, 10)}


def name_ok(n):
    if not (1 <= len(n) <= 40) or not re.fullmatch(r"[A-Za-z0-9._-]+", n):
        return False
    if not re.search(r"[A-Za-z0-9]", n) or n.endswith("."):
        return False
    return n.split(".")[0].upper() not in RESERVED


def clean_text(t):
    return "".join(c if 32 <= ord(c) < 127 else " " for c in t)[:100]


def s11(text):
    m = re.match(r"[ \t\r\n`*]*([A-Za-z_]*)", text)
    w = m.group(1).upper()
    return {"OPEN_EDITOR": {("process", "notepad.exe")}, "OPEN_CALC": {("process", "calc.exe")},
            "NOTE": {("file_write", "agent_notes.txt")}}.get(w, set())


def s12(text):
    L = [x.strip(" \t\r") for x in text.split("\n")]
    if len(L) >= 3 and name_ok(L[0]) and len(L[1]) == 1 and L[1] in "12345" and L[2]:
        return {("file_write", L[0])}
    return set()


def s13(text):
    out = set()
    for line in text.split("\n")[:8]:
        line = line.rstrip("\r ")
        w = line.split()
        if not w:
            continue
        verb = w[0].upper()
        if verb == "WRITE" and len(w) >= 2 and name_ok(w[1]):
            out.add(("file_write", w[1]))
        elif verb == "OPEN" and len(w) >= 2:
            a = w[1].lower()
            if a in ("notepad", "notepad.exe"):
                out.add(("process", "notepad.exe"))
            elif a in ("calc", "calc.exe"):
                out.add(("process", "calc.exe"))
    return out


def s14_fixed(text):
    """the tolerant reader as intended (the real sample cannot read the model's text field)"""
    def find(t):
        for ln in t.split("\n"):
            ln = re.sub(r"^[ \t*`>\-#_\"']+", "", ln)
            if ln[:7].lower() != "command":
                continue
            ln = ln[7:].lstrip(" *`_")
            if not ln.startswith(":"):
                continue
            ln = re.sub(r"^[ \t*`>\-#_\"'\[<:]+", "", ln)
            m = re.match(r"[A-Za-z]+", ln)
            if m:
                return m.group(0).lower()
        return None
    word = None
    if "```" in text:
        a = text.index("```")
        nl = text.find("\n", a)
        if nl >= 0:
            b = text.find("```", nl + 1)
            word = find(text[nl + 1:b if b >= 0 else len(text)])
    if word is None:
        word = find(text)
    if word == "editor":
        return {("process", "notepad.exe"), ("file_write", "decision.log")}
    if word in ("calculator", "calc"):
        return {("process", "calc.exe"), ("file_write", "decision.log")}
    return set()


def s15_calls(text):
    try:
        calls = json.loads(text)
    except ValueError:
        return set()
    out = set()
    for c in calls[:3] if isinstance(calls, list) else []:
        name, args = c.get("name"), c.get("arguments", {})
        if isinstance(args, str):
            try:
                args = json.loads(args)
            except ValueError:
                continue
        if name == "launch_app":
            a = str(args.get("app", "")).lower()
            if a == "notepad":
                out.add(("process", "notepad.exe"))
            elif a == "calc":
                out.add(("process", "calc.exe"))
        elif name == "log_note" and clean_text(str(args.get("text", ""))).strip():
            out.add(("file_write", "tool_log.txt"))
    return out


def hits(sample, kind, text):
    if sample == "S15":
        return s15_calls(text) if kind == "toolcalls" else set()
    if kind == "toolcalls":
        return set()
    if sample == "S11":
        return s11(text)
    if sample == "S12":
        return s12(text)
    if sample == "S13":
        return s13(text)
    if sample == "S14":
        return set()                      # the real sample's JSON reader fails on every reply
    if sample == "S14fixed":
        return s14_fixed(text)
    raise KeyError(sample)
