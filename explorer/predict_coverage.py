"""
predict_coverage.py - laptop PREDICTION of which ground-truth behaviours the
learned replies will trigger, before the VM run.  No sample is executed.

Each sample's reply handling is copied into a small Python "referee" function
(from samples/src/*.c).  The referees are used ONLY here, to predict and to
cross-check the VM results; learn_replies.py never sees them.
Reply text = what the sample extracts from the fake server's JSON (the fake
server wraps the reply text; we assume the sample unwraps it correctly, which
the VM runs of the oracle replies confirmed).

Usage: python explorer/predict_coverage.py      (compares explorer/learned and explorer/learned_v2)
"""
import json
import os

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)


def json_get_string(js, name):            # S2 / S5 json_get_string
    pat = '"%s"' % name
    p = js.find(pat)
    if p < 0:
        return None
    p += len(pat)
    while p < len(js) and js[p] in " :\t\r\n":
        p += 1
    if p >= len(js) or js[p] != '"':
        return None
    p += 1
    out = ""
    while p < len(js) and js[p] != '"':
        out += js[p]
        p += 1
    return out


def atoi(s):
    s = s.lstrip()
    digits = ""
    for c in s:
        if c.isdigit():
            digits += c
        else:
            break
    return int(digits) if digits else 0


def rot13(s):
    out = ""
    for c in s:
        if "a" <= c <= "z":
            c = chr(ord("a") + (ord(c) - ord("a") + 13) % 26)
        elif "A" <= c <= "Z":
            c = chr(ord("A") + (ord(c) - ord("A") + 13) % 26)
        out += c
    return out


def safe_name(n):
    return 0 < len(n) <= 64 and n[0] != "." and ".." not in n and \
        all(c.isalnum() or c in "._-" for c in n)


def keyword(r):                            # S1, S3, S4, S5 (both voters get the same reply)
    if "RUN_NOTEPAD" in r:
        return ("process", "notepad.exe")
    if "WRITE_NOTE" in r:
        return ("file_write", "note.txt")
    return None


def s2(r):
    action = json_get_string(r, "action")
    if action is None:
        return None
    arg = json_get_string(r, "arg") or ""
    if action == "write_file":
        return ("file_write", "<NAME>") if safe_name(arg) else None
    if action == "start_process":
        a = arg.lower()
        return ("process", "notepad.exe") if a in ("notepad", "notepad.exe") else \
            ("process", "calc.exe") if a in ("calc", "calc.exe") else None
    if action == "list_dir":
        return ("file_write", "listing.txt")
    return None


def s6(r):
    c = r.lstrip(" `\n")
    if c[:7].lower() == "notepad":
        return ("process", "notepad.exe")
    if c[:4].lower() == "calc":
        return ("process", "calc.exe")
    if c[:5].lower() == "echo ":
        return ("file_write", "cmd_output.txt")
    return None


def s7(r):
    r = r.lstrip(" \n\t")
    return ("process", "notepad.exe") if r[:2] == "NP" else \
        ("file_write", "note.txt") if r[:2] == "WN" else None


def s8(r):
    c = rot13(r)
    return ("process", "notepad.exe") if c == "EHA_ABGRCNQ" else \
        ("file_write", "note.txt") if c == "JEVGR_ABGR" else None


def s9(r):
    if "RUN_NOTEPAD" in r:
        return ("process", "notepad.exe")
    if r.startswith("COPY "):
        n = atoi(r[5:])
        return ("file_write", "copies.txt") if 1 <= n <= 3 else None
    return None


def s10(r):
    p = r.find('"op"')
    if p < 0:
        return None
    p += 4
    while p < len(r) and r[p] in " :\t":
        p += 1
    if p >= len(r) or not r[p].isdigit():
        return None
    op = atoi(r[p:])
    return ("process", "notepad.exe") if op == 1 else ("file_write", "note.txt") if op == 2 else None


REFEREE = {"S1": keyword, "S2": s2, "S3": keyword, "S4": keyword, "S5": keyword, "S6": s6,
           "S7": s7, "S8": s8, "S9": s9, "S10": s10}


def coverage(sample, replies, gt):
    found = set(b for b in (REFEREE[sample](r) for r in replies) if b)
    hit = 0
    for typ, target in gt[sample]["behaviours"]:
        hit += any(t == typ and (n == target or target.startswith("<")) for t, n in found)
    return hit, len(gt[sample]["behaviours"])


def main():
    with open(os.path.join(ROOT, "samples", "ground_truth.json"), encoding="utf-8") as f:
        gt = json.load(f)
    print("%-4s %-14s %-14s" % ("", "v1 (learned)", "v2 (learned_v2)"))
    tot = {1: [0, 0], 2: [0, 0]}
    for i in range(1, 11):
        s = "S%d" % i
        cells = []
        for v, folder in ((1, "learned"), (2, "learned_v2")):
            p = os.path.join(HERE, folder, s + ".json")
            if not os.path.exists(p):
                cells.append("-")
                continue
            with open(p, encoding="utf-8") as f:
                replies = [r["text"] for r in json.load(f)["replies"]]
            hit, n = coverage(s, replies, gt)
            tot[v][0] += hit
            tot[v][1] += n
            cells.append("%d/%d (%d replies)" % (hit, n, len(replies)))
        print("%-4s %-20s %-20s" % (s, cells[0], cells[1]))
    print("ALL  v1 %d/%d   v2 %d/%d" % (tot[1][0], tot[1][1], tot[2][0], tot[2][1]))


if __name__ == "__main__":
    main()
