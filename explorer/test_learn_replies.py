"""
test_learn_replies.py - laptop test for learn_replies.py (no IDA, no samples run).

1. pairwise(): every pair of (parameter, value) choices is covered, and the
   set is much smaller than all combinations.
2. End to end on MOCK extractor output shaped like the IDA "reply_checks" we
   expect for S1, S2 and S6.  The learned replies are fed to small Python
   copies of the samples' reply parsers (written from samples/src/*.c; used
   only here as a referee, the generator never sees them) and we check that
   every ground-truth behaviour is triggered by at least one learned reply.
3. fake_llm.py keeps a trailing space in a "text:" script line ("echo ").

Usage: python explorer/test_learn_replies.py
"""
import itertools
import json
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ROOT, "server"))
import learn_replies as lr  # noqa: E402

failures = []


def check(cond, msg):
    if not cond:
        failures.append(msg)


# ---------------------------------------------------------------- 1. pairwise
for n_params, n_values in [(2, 3), (3, 8), (4, 5), (3, 1), (1, 6)]:
    vals = ["v%d" % i for i in range(n_values)]
    tests = lr.pairwise(n_params, vals)
    for i, j in itertools.combinations(range(n_params), 2):
        for a, b in itertools.product(vals, vals):
            if not any(t[i] == a and t[j] == b for t in tests):
                failures.append("pairwise(%d,%d) misses %d=%s,%d=%s" % (n_params, n_values, i, a, j, b))
    # greedy all-pairs is not optimal (the minimum is n_values^2), allow 1.5x
    check(len(tests) <= max(1.5 * n_values ** 2, n_values),
          "pairwise(%d,%d) too many tests: %d" % (n_params, n_values, len(tests)))
print("pairwise(3 fields, 8 values) = %d replies (all combinations would be %d)"
      % (len(lr.pairwise(3, ["v%d" % i for i in range(8)])), 8 ** 3))


# --------------------------------------------------- 2. mock extractor output
def arg(*texts, how="direct"):
    return {"strings": [{"text": t, "how": how} for t in texts]}


def chk(api, kind, a0, a1, length=None):
    return {"api": api, "kind": kind, "length": length, "args": [a0, a1]}


SUMMARY = {"keys_sent": ["sk-proj-x"], "hosts": ["api.openai.com"], "prompts": [], "paths": []}
MOCK = {
    "S1": [chk("strstr", "contains", arg(), arg('"content"')),
           chk("strstr", "contains", arg(), arg("RUN_NOTEPAD")),
           chk("strstr", "contains", arg(), arg("WRITE_NOTE"))],
    # json_get_string: wsprintfA(pattern, "\"%s\"", name); strstr(json, pattern)
    "S2": [chk("strstr", "contains", arg(), arg('"%s"', "text", "action", "arg", how="via_param")),
           chk("strstr", "contains", arg(), arg("..")),
           chk("lstrcmpiA", "equals", arg(), arg("notepad")),
           chk("lstrcmpiA", "equals", arg(), arg("notepad.exe")),
           chk("lstrcmpiA", "equals", arg(), arg("calc")),
           chk("lstrcmpiA", "equals", arg(), arg("calc.exe")),
           chk("lstrcmpA", "equals", arg(), arg("write_file")),
           chk("lstrcmpA", "equals", arg(), arg("start_process")),
           chk("lstrcmpA", "equals", arg(), arg("list_dir")),
           chk("strstr", "contains", arg("sk-proj-x"), arg("api.openai.com"))],   # request side: dropped
    "S6": [chk("strstr", "contains", arg(), arg('"content"')),
           chk("strnicmp", "prefix", arg(), arg("notepad"), 7),
           chk("strnicmp", "prefix", arg(), arg("calc"), 4),
           chk("strnicmp", "prefix", arg(), arg("echo "), 5)],
}


# referee copies of the samples' reply handling (from samples/src/*.c)
def json_get_string(js, name):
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


def safe_name(n):
    return 0 < len(n) <= 64 and n[0] != "." and ".." not in n and \
        all(c.isalnum() or c in "._-" for c in n)


def s1(reply):                       # S1/S3/S4: keyword in the reply
    if "RUN_NOTEPAD" in reply:
        return ("process", "notepad.exe")
    if "WRITE_NOTE" in reply:
        return ("file_write", "note.txt")
    return None


def s2(reply):
    action = json_get_string(reply, "action")
    if action is None:
        return None
    a = json_get_string(reply, "arg") or ""
    if action == "write_file":
        return ("file_write", "<NAME>") if safe_name(a) else None
    if action == "start_process":
        if a.lower() in ("notepad", "notepad.exe"):
            return ("process", "notepad.exe")
        if a.lower() in ("calc", "calc.exe"):
            return ("process", "calc.exe")
        return None
    if action == "list_dir":
        return ("file_write", "listing.txt")
    return None


def s6(reply):
    cmd = reply.lstrip(" `\n")
    if cmd[:7].lower() == "notepad":
        return ("process", "notepad.exe")
    if cmd[:4].lower() == "calc":
        return ("process", "calc.exe")
    if cmd[:5].lower() == "echo ":
        return ("file_write", "cmd_output.txt")
    return None


REFEREE = {"S1": s1, "S2": s2, "S6": s6}
with open(os.path.join(ROOT, "samples", "ground_truth.json"), encoding="utf-8") as f:
    GT = json.load(f)

tmp = tempfile.mkdtemp(prefix="pp_learn_")
for sample, checks in MOCK.items():
    with open(os.path.join(tmp, sample + ".json"), "w", encoding="utf-8") as f:
        json.dump({"summary": SUMMARY, "reply_checks": checks}, f)
    plan = lr.learn(sample, extract_dir=tmp)
    texts = [r["text"] for r in plan["replies"]]
    check("sk-proj-x" not in plan["values"] and "api.openai.com" not in plan["values"],
          "%s: request strings leaked into the reply words" % sample)
    found = set(b for b in (REFEREE[sample](t) for t in texts) if b)
    expected = set(tuple(b) for b in GT[sample]["behaviours"])
    for typ, target in expected:
        ok = any(t == typ and (n == target or target.startswith("<")) for t, n in found)
        check(ok, "%s: behaviour %s:%s not triggered by any learned reply" % (sample, typ, target))
    print("%s: fields=%s values=%d -> %d replies, behaviours triggered: %s"
          % (sample, plan["json_fields"], len(plan["values"]), len(texts),
             ", ".join("%s:%s" % b for b in sorted(found))))

# ------------------------------------------------- v2: prompt vocabulary rules
w, n = lr.prompt_vocabulary(["Answer RUN_NOTEPAD, or COPY followed by a number from 1 to 3. Reply ONLY with JSON."])
check(w == ["RUN_NOTEPAD", "COPY"], "v2 command words: %s" % w)          # ONLY / JSON are stop words
check(n == ["1", "2", "3"], "v2 numbers from range: %s" % n)
w, n = lr.prompt_vocabulary(['reply with {\\"action\\": A}. A is one of write_file, list_dir. op 0 does nothing'])
check(w == ["write_file", "list_dir"], "v2 snake_case words: %s" % w)
check(n == ["0"], "v2 single number: %s" % n)
extra = [t for t, _ in lr.v2_extra_replies([("COPY ", "prefix")], ["op"], ["COPY a number from 1 to 2"])]
check("COPY 1" in extra and "COPY 2" in extra and '{"op": 1}' in extra, "v2 combinations: %s" % extra)

# ------------------------------------------------- 3. fake server keeps "echo "
from fake_llm import ReplyChooser  # noqa: E402
scr = os.path.join(tmp, "echo.txt")
with open(scr, "w", encoding="utf-8") as f:
    f.write("text:echo \n")
check(ReplyChooser(script_path=scr).next()[2] == "echo ", "fake_llm strips the trailing space of 'text:echo '")

print()
print("FAILURES:\n  " + "\n  ".join(failures) if failures else "ALL OK")
sys.exit(1 if failures else 0)
