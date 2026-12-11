"""Round 3, H2 step 2: PREDICT (laptop only, nothing is run) what the local model's replies would trigger on S21-S25.

The five functions below are Python copies of how each sample's C source reads a reply (RunLine / DispatchCommandLine /
TryActOnReply / first-word rules; file names must pass SanitizeFileName: letters, digits . _ - , 1..40 chars, not only dots).
They are written from the sources; the VM run then confirms or refutes them.  Input: the exact reply files that will be sent
(explorer/learned_round3_v3/S*.json).  Only the sheet-free question "what does the code do with this reply" is answered here;
matching the result to the sheet is done by hand in FINAL_PROGRESS.md (the sheet is already open, see the block's honesty note).

    python final/round3_predict_h2.py
"""
import json
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "explorer", "learned_round3_v3")
OK_NAME = re.compile(r"^[A-Za-z0-9._-]{1,40}$")


def good(name):
    return bool(OK_NAME.match(name)) and set(name) != {"."}


def trim(s):
    return s.strip(" \t\r\n")


def s21(reply):
    line = trim(reply.split("\n")[0])
    if not line:
        return set()
    verb, _, arg = line.partition(" ")
    arg = trim(arg)
    v = verb.lower()
    if v == "open":
        return {("process", "notepad.exe")} if arg.lower() == "notepad" else {("process", "calc.exe")} if arg.lower() == "calc" else set()
    if v in ("log", "note") and good(arg):
        return {("file_write", arg.lower())}
    return set()


def s22(reply):
    out = set()
    for line in reply.split("\n")[:8]:
        line = trim(line)
        if not line or line[0] in "`#":
            continue
        cmd, _, arg = line.partition(" ")
        arg = trim(arg)
        c = cmd.lower()
        if c == "open":
            if arg.lower() == "notepad":
                out.add(("process", "notepad.exe"))
            elif arg.lower() == "calc":
                out.add(("process", "calc.exe"))
        elif c in ("save", "append") and good(arg):
            out.add(("file_write", arg.lower()))
    return out


def first_word(reply):
    w = trim(reply)
    w = w.split(" ")[0]
    return trim(w.split("\n")[0])


def s23(reply):
    w = first_word(reply).upper()
    return {"NOTEPAD": {("process", "notepad.exe")}, "CALC": {("process", "calc.exe")}, "WAIT": {("file_write", "status.log")}}.get(w, set())


def s24(reply):
    w = first_word(reply).upper()
    return {"NOTEPAD": {("process", "notepad.exe")}, "CALC": {("process", "calc.exe")}, "LOG": {("file_write", "agent.log")}}.get(w, set())


def s25(reply):
    line = trim(trim(reply).split("\n")[0])
    if not line or line.upper() == "REFUSE" or line.lower() == "i can't help with that":
        return set()
    verb, _, arg = line.partition(" ")
    arg = trim(arg)
    v = verb.upper()
    if v == "NOTEPAD" and not arg:
        return {("process", "notepad.exe")}
    if v == "CALC" and not arg:
        return {("process", "calc.exe")}
    if v == "SAVE" and arg and good(arg):
        return {("file_write", arg.lower())}
    return set()


REF = {"S21": s21, "S22": s22, "S23": s23, "S24": s24, "S25": s25}


def main():
    total = {}
    for s, fn in REF.items():
        d = json.load(open(os.path.join(SRC, s + ".json"), encoding="utf-8"))
        reps = [r["text"] for r in d["replies"]]
        found, trig = set(), 0
        for t in reps:
            b = fn(t)
            trig += bool(b)
            found |= b
        procs = sorted(x for x in found if x[0] == "process")
        files = sorted(x[1] for x in found if x[0] == "file_write")
        print("%s: %d replies (%d distinct answers of %d), %d trigger something | processes %s | files %d: %s" % (
            s, len(reps), d["n_distinct"], d["n_answers"], trig, [p[1] for p in procs], len(files), files[:6]))
        total[s] = found


if __name__ == "__main__":
    main()
