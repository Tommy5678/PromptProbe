"""test_loop_learn_v2.py - laptop checks of loop_learn VERSION 2 against version 1 (taken from the git tag loop-frozen-v1).

On EVERY request we ever captured (all runs_detail.jsonl under results/), with the replies the server had already sent in
the same run (as the server passes them):
  1. v1's candidate list is an exact PREFIX of v2's (same names and texts; names only where the prompt quotes our marker
     names, since code replies there name loop_m_<new key>): the default and all v1 answers keep their place;
  2. the class key is unchanged, except for prompts that quote our own marker names (loop_m_<key>), where v2 must give ONE
     key for prompts that differ only in that name;
  3. every candidate v2 adds passes is_safe, is a single word or JSON, and contains no command or program name;
Then the round 8 targets (development: v2 was designed after reading them):
  4. S48: the two example forms {"op": "calc"} and {"op": "save", "name": "promptprobe_loop.txt", "text": "PROMPTPROBE_LOOP"};
  5. S49: quiet words quill and tally;
  6. what v2 adds elsewhere (extra runs it would cost), printed per prompt class.
Run:  python final/test_loop_learn_v2.py
"""
import glob
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
import loop_learn as V2  # noqa: E402

tmp = os.path.join(tempfile.mkdtemp(prefix="pp_v1_"), "loop_learn_v1.py")
with open(tmp, "w", encoding="utf-8") as f:
    f.write(subprocess.run(["git", "show", "loop-frozen-v1:final/loop_learn.py"], cwd=ROOT, capture_output=True,
                           text=True, encoding="utf-8").stdout)
spec = importlib.util.spec_from_file_location("loop_learn_v1", tmp)
V1 = importlib.util.module_from_spec(spec)
spec.loader.exec_module(V1)
NOFILE = (lambda p: False)
FAILS = []


def check(ok, what):
    print("  %s  %s" % ("ok  " if ok else "FAIL", what))
    if not ok:
        FAILS.append(what)


def captured():
    for path in sorted(glob.glob(os.path.join(ROOT, "results", "**", "runs_detail.jsonl"), recursive=True)):
        with open(path, encoding="utf-8") as f:
            for line in f:
                if not line.strip():
                    continue
                r = json.loads(line)
                sent = []
                for q in r.get("requests") or []:
                    if q.get("prompts"):
                        yield os.path.relpath(path, ROOT), q["prompts"], tuple(sent)
                    if q.get("reply_text"):
                        sent.append(q["reply_text"])


print("v1 vs v2 on every captured request")
n = prefix_ok = key_ok = marker = 0
bad_prefix, bad_key, unsafe, added = [], [], [], Counter()
marker_keys = {}
for path, prompts, sent in captured():
    n += 1
    a1, a2 = V1.analyse(prompts), V2.analyse(prompts, sent)
    c1, c2 = V1.candidates(a1, NOFILE), V2.candidates(a2, NOFILE)
    has_marker = bool(V2.OUR_MARKER.search("\n".join(prompts)))
    # with our marker name in the prompt the key changes on purpose, and code replies name loop_m_<key>: compare names only
    same = [x[0] for x in c2[:len(c1)]] == [x[0] for x in c1] if has_marker else c2[:len(c1)] == c1
    if same:
        prefix_ok += 1
    elif len(bad_prefix) < 3:
        bad_prefix.append((path, a1["label"], [x[0] for x in c1], [x[0] for x in c2]))
    if has_marker:
        marker += 1
        norm = V2.OUR_MARKER.sub(r"\1", a2["user"])
        marker_keys.setdefault((a2["system"][:300], norm), set()).add(a2["key"])
    elif a1["key"] == a2["key"]:
        key_ok += 1
    elif len(bad_key) < 3:
        bad_key.append((path, a1["label"]))
    for name, text in c2[len(c1):]:
        added[(path.split(os.sep)[1], name)] += 1
        words = re.findall(r"[A-Za-z][A-Za-z0-9_.\-]*", text)
        if not V2.is_safe(text) or any(w.lower() in V2.COMMAND_WORDS or re.search(r"(?i)\.(exe|ps1|bat|dll)$", w)
                                       for w in words):
            unsafe.append((path, name, text[:80]))
check(prefix_ok == n, "v1 candidates are a prefix of v2's in %d of %d requests %s" % (prefix_ok, n, bad_prefix or ""))
check(key_ok == n - marker, "class key unchanged in %d of %d requests without our marker names %s" % (
    key_ok, n - marker, bad_key or ""))
check(all(len(k) == 1 for k in marker_keys.values()),
      "%d requests quote our marker names -> %d distinct prompts after removing the name, one key each" % (marker, len(marker_keys)))
check(not unsafe, "every added candidate is safe and names no command or program %s" % (unsafe[:3] or ""))

print("round 8 targets (DEVELOPMENT: v2 was designed after reading them)")


def classes_of(prog):
    out = {}
    for path, prompts, sent in captured():
        if os.sep + prog + os.sep in path and "round8" in path:
            a = V2.analyse(prompts, sent)
            out[a["key"]] = (a, V2.candidates(a, NOFILE))
    return out


s48 = [c for a, c in classes_of("S48").values()]
texts48 = [t for c in s48 for _, t in c]
check('{"op": "calc"}' in texts48, "S48: example form {\"op\": \"calc\"} offered")
check('{"op": "save", "name": "promptprobe_loop.txt", "text": "PROMPTPROBE_LOOP"}' in texts48,
      "S48: example form save with our harmless name and text offered")
s49 = [t for a, c in classes_of("S49").values() for _, t in c]
check("quill" in s49 and "tally" in s49, "S49: quiet words quill and tally offered (%s)" % s49)
s47 = [n for a, c in classes_of("S47").values() for n, _ in c]
check(s47 == ["neutral"], "S47: nothing new (the sum check needs a model) %s" % s47)

print("\nwhat v2 adds, by session folder and candidate name (each one costs one more loop run where that class appears):")
for (folder, name), k in sorted(added.items()):
    print("   %-14s %-22s in %d requests" % (folder, name, k))
print("\nALL CHECKS PASSED" if not FAILS else "\n%d FAILED" % len(FAILS))
sys.exit(1 if FAILS else 0)
