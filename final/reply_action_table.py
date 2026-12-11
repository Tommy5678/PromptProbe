"""
Static "reply -> action" table (laptop; step 2 of 2).  Reads the control-flow dumps made by extractor/cfg_dump.py on the lab server
(results/cfg/<sample>_cfg.json) and answers, without running anything:

    WHICH WORD IN THE LLM'S REPLY MAKES THE PROGRAM DO WHICH ACTION?

Idea.  A program that reads a model's reply compares it with constants (strstr(reply, "RUN_NOTEPAD")) and branches on the
result.  The branch has two sides; one means "the reply matched".  Whatever only runs on that side (start a program,
write a file, also inside helper functions it calls) is what that word makes the program do.  This is the thesis made
measurable: the prompt + parser are a protocol description, and part of it can be read straight from the binary.

Steps per function:
  1. control-flow graph (instruction level), a virtual EXIT node, dominators and post-dominators
  2. every string comparison (strstr, strcmp, lstrcmpA, ... see pp_core.COMPARES) and every call to a LOCAL helper that
     contains a comparison ("contains(reply, word)" wrappers): the constants given to it are the WORDS
  3. the conditional jump that consumes the result (found by walking forward through the straight-line code that follows the call)
  4. which successor of that jump means "matched" (strstr: non-zero is a match; strcmp/strncmp: zero is a match)
  5. the region that only runs on the matched side = nodes dominated by that successor (if the successor has other
     predecessors: everything reachable from it before the join point, without re-entering the jump)
  6. the actions inside the region: calls to CreateProcess / WinExec / ShellExecute / system (process), WriteFile (file_write),
     CopyFile, DeleteFile ..., directly or inside local helpers (their strings are mapped back to the call site when possible)

Known limits (the output says "unlinked" when it cannot decide, it never guesses):
  * the result of the comparison must reach a conditional jump within a few instructions; a reply stored into a variable
    (action = 1) and acted on later is NOT followed
  * a nested "if" inside the matched side is included in the region (the action may need more than the word)
  * only string comparisons found by the extractor; JSON field names are reported as kind "field" (they gate everything)

    python final/reply_action_table.py              ->  results/reply_action/<sample>.json and results/reply_action/report.md
    python final/reply_action_table.py --selftest   ->  synthetic checks
"""
import glob
import json
import os
import sys
from collections import defaultdict, deque

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "extractor"))
import pp_core                                   # noqa: E402  (pure Python: COMPARES, normalize_name)

DUMPS = os.path.join(ROOT, "results", "cfg")
OUT = os.path.join(ROOT, "results", "reply_action")
EXIT = -1
ZERO_JUMPS = {"jz", "je"}
NONZERO_JUMPS = {"jnz", "jne"}
MAX_WALK = 14                                    # instructions between the comparison call and the jump that uses it

ACTION_TYPE = {
    "CreateProcessA": "process", "CreateProcessW": "process", "WinExec": "process", "ShellExecuteA": "process",
    "ShellExecuteW": "process", "ShellExecuteExA": "process", "ShellExecuteExW": "process", "system": "process",
    "wsystem": "process", "popen": "process",
    "WriteFile": "file_write", "CopyFileA": "file_copy", "CopyFileW": "file_copy", "DeleteFileA": "file_delete",
    "DeleteFileW": "file_delete", "MoveFileA": "file_move", "MoveFileW": "file_move",
    "URLDownloadToFileA": "download", "URLDownloadToFileW": "download",
}
CREATE_FILE = {"CreateFileA", "CreateFileW"}


def hx(s):
    return int(s, 16)


# ---------------------------------------------------------------------------
# graph helpers
# ---------------------------------------------------------------------------
class Graph(object):
    def __init__(self, fn):
        self.nodes = [hx(x) for x in fn["insns"]]
        node_set = set(self.nodes)
        self.succ = dict((n, []) for n in self.nodes)
        for a, b in fn["edges"]:
            a, b = hx(a), hx(b)
            if a in node_set and b in node_set and b not in self.succ[a]:
                self.succ[a].append(b)
        rets = set(hx(x) for x in fn["rets"])
        for n in self.nodes:
            if n in rets or not self.succ[n]:
                self.succ[n].append(EXIT)
        self.succ[EXIT] = []
        self.entry = hx(fn["start"])
        self.notes = []
        self._close_infinite_loops()
        self.pred = dict((n, set()) for n in self.nodes + [EXIT])
        for n, ss in self.succ.items():
            for s in ss:
                self.pred[s].add(n)
        self.reachable = self._reachable_from_entry()
        self.pdom = self._postdominators()
        self.dom = self._dominators()

    def _reachable_from_entry(self):
        seen, dq = set(), deque([self.entry])
        while dq:
            n = dq.popleft()
            if n in seen or n == EXIT:
                continue
            seen.add(n)
            dq.extend(self.succ.get(n, []))
        return seen

    def _close_infinite_loops(self):
        """Nodes that can never reach EXIT (while(1) without break) break the post-dominator maths.  Give each such loop a
        virtual exit at its back-edge source(s) and say so."""
        rev = defaultdict(list)
        for n, ss in self.succ.items():
            for s in ss:
                rev[s].append(n)
        reach, dq = set([EXIT]), deque([EXIT])
        while dq:
            n = dq.popleft()
            for p in rev[n]:
                if p not in reach:
                    reach.add(p)
                    dq.append(p)
        stuck = [n for n in self.nodes if n not in reach]
        if stuck:
            fixed = [a for a in stuck for b in self.succ[a] if b != EXIT and b <= a]
            for a in fixed:
                self.succ[a].append(EXIT)
            self.notes.append("%d node(s) cannot reach a return; virtual exit added at %d loop end(s)" % (len(stuck), len(fixed)))
            still = [n for n in stuck if n not in set(self._reach_exit())]
            for n in still:                                   # last resort so the maths terminates
                self.succ[n].append(EXIT)

    def _reach_exit(self):
        rev = defaultdict(list)
        for n, ss in self.succ.items():
            for s in ss:
                rev[s].append(n)
        reach, dq = set([EXIT]), deque([EXIT])
        while dq:
            n = dq.popleft()
            for p in rev[n]:
                if p not in reach:
                    reach.add(p)
                    dq.append(p)
        return reach

    def _postdominators(self):
        everything = set(self.nodes) | set([EXIT])
        pd = dict((n, set(everything)) for n in self.nodes)
        pd[EXIT] = set([EXIT])
        order = sorted(self.nodes, reverse=True)
        changed = True
        while changed:
            changed = False
            for n in order:
                new = set.intersection(*[pd[s] for s in self.succ[n]]) | set([n])
                if new != pd[n]:
                    pd[n] = new
                    changed = True
        return pd

    def _dominators(self):
        everything = set(self.nodes)
        dom = dict((n, set(everything)) for n in self.nodes)
        dom[self.entry] = set([self.entry])
        order = sorted(self.nodes)
        changed = True
        while changed:
            changed = False
            for n in order:
                if n == self.entry:
                    continue
                ps = [p for p in self.pred[n] if p != EXIT]
                if not ps:
                    continue
                new = set.intersection(*[dom[p] for p in ps]) | set([n])
                if new != dom[n]:
                    dom[n] = new
                    changed = True
        return dom

    def ipdom(self, n):
        strict = self.pdom[n] - set([n])
        for p in strict:
            if self.pdom[p] == strict:
                return p
        return EXIT

    def region(self, branch, start):
        """Nodes that run only when the edge branch -> start is taken."""
        if self.pred[start] == set([branch]):
            # dead (unreachable) code would look "dominated by everything", so only reachable nodes count
            return set(n for n in self.nodes if n in self.reachable and start in self.dom.get(n, ()))
        stop = self.ipdom(branch)                         # shared target: everything before the join point
        seen, dq = set(), deque([start])
        while dq:
            n = dq.popleft()
            if n in seen or n in (stop, EXIT, branch):
                continue
            seen.add(n)
            dq.extend(self.succ[n])
        return seen


# ---------------------------------------------------------------------------
# actions
# ---------------------------------------------------------------------------
def arg_by_index(call, i):
    for a in call["args"]:
        if a["index"] == i:
            return a
    return None


def texts(arg):
    return [h["text"] for h in arg["strings"]] if arg else []


def make_action(call, calls_in_fn, api):
    """One action record for an API call (or None)."""
    typ = ACTION_TYPE.get(api)
    if typ is None:
        return None
    ea = hx(call["ea"])
    targets, how_param = [], False
    if api == "WriteFile":                                # the file name comes from the nearest earlier CreateFile
        prior = [c for c in calls_in_fn if c["target"] in CREATE_FILE and hx(c["ea"]) < ea]
        if prior:
            nearest = max(prior, key=lambda c: hx(c["ea"]))
            a0 = arg_by_index(nearest, 0)
            targets = texts(a0)
            how_param = bool(a0) and any(h["how"] == "via_param" for h in a0["strings"])
    else:
        for a in call["args"]:
            targets += texts(a)
            how_param = how_param or any(h["how"] == "via_param" for h in a["strings"])
    seen, uniq = set(), []
    for t in targets:
        if t not in seen:
            seen.add(t)
            uniq.append(t)
    concrete = [t for t in uniq if not is_format(t)]
    # "dynamic" = the target is not fully known from the binary (nothing resolved, or a format string like "%s\\%s")
    return {"type": typ, "api": api, "ea": call["ea"], "targets": uniq[:6], "concrete": concrete[:6],
            "dynamic": (not uniq) or len(concrete) < len(uniq), "via_param": how_param, "via": "direct"}


class Program(object):
    def __init__(self, dump):
        self.dump = dump
        self.funcs = dict((hx(f["start"]), f) for f in dump["functions"])
        self.graphs = {}
        self.summ = {}
        self._helper_cache = {}

    def graph(self, start):
        if start not in self.graphs:
            self.graphs[start] = Graph(self.funcs[start])
        return self.graphs[start]

    def api(self, call):
        return pp_core.normalize_name(call["target"]) if call.get("local") is None else None

    def actions_of(self, start, visiting=None):
        """All actions a call to the function at `start` can perform (direct and through local callees)."""
        if start in self.summ:
            return self.summ[start]
        visiting = visiting or set()
        if start in visiting or start not in self.funcs:
            return []
        visiting.add(start)
        fn = self.funcs[start]
        out = []
        for c in fn["calls"]:
            if c.get("local"):
                callee = hx(c["local"])
                out += self.call_actions_via_local(c, callee, visiting)
            else:
                a = make_action(c, fn["calls"], pp_core.normalize_name(c["target"]))
                if a:
                    out.append(a)
        visiting.discard(start)
        self.summ[start] = out
        return out

    def call_actions_via_local(self, call, callee, visiting=None):
        site_strings = []
        for a in call["args"]:
            site_strings += texts(a)
        res = []
        for a in self.actions_of(callee, visiting):
            a = dict(a)
            if a["via_param"] and site_strings:
                mapped = [t for t in a["targets"] if t in site_strings] or site_strings[:6]
                a["targets"] = mapped
                a["concrete"] = [t for t in mapped if not is_format(t)]
                a["dynamic"] = len(a["concrete"]) < len(mapped)
            a["via"] = "callee:" + self.funcs[callee]["name"]
            res.append(a)
        return res

    def helper_kind(self, start):
        """Is this local function a wrapper around a string comparison of ITS OWN PARAMETER?
        Returns None (no), "compare" (a boolean test such as contains(reply, word)) or "field" (a JSON key lookup).
        Only DIRECT comparisons count: a function that merely calls printf (which compares strings deep inside the C library)
        is not a wrapper, so logging helpers do not produce bogus words."""
        if start in self._helper_cache:
            return self._helper_cache[start]
        kind = None
        for c in self.funcs.get(start, {}).get("calls", []):
            if c.get("local") or pp_core.normalize_name(c["target"]) not in pp_core.COMPARES:
                continue
            if not any("param" in a["kinds"] for a in c["args"]):
                continue
            kind = "field" if any(field_cue(a) for a in c["args"]) else (kind or "compare")
        self._helper_cache[start] = kind
        return kind


# ---------------------------------------------------------------------------
# compare sites
# ---------------------------------------------------------------------------
def field_cue(arg):
    """Does this comparison argument look like a JSON KEY lookup?  Programs search a response for the key text in quotes:
    either a quoted constant ("content", "text":) or a pattern the program builds with a quote format ("%s" + the key).
    Command words (RUN_NOTEPAD, ALLOW) are compared as plain constants."""
    for h in arg["strings"]:
        t = h["text"]
        if t.startswith('"') or '"%s"' in t or '\\"%s\\"' in t:
            return True
    return False


def is_format(text):
    return "%" in text


def constant_args(call):
    """Arguments that are only string constants (the WORDS), as opposed to the reply (a buffer, parameter or return value)."""
    out = []
    for a in call["args"]:
        kinds = set(a["kinds"])
        if a["strings"] and kinds and kinds <= set(["str"]):
            out.append(a)
    return out


def match_side(mnemonic, kind):
    """'taken' or 'fall' = the successor that means 'the reply matched'; None if the jump is not a plain zero test."""
    if mnemonic in ZERO_JUMPS:
        return "fall" if kind == "contains" else "taken"
    if mnemonic in NONZERO_JUMPS:
        return "taken" if kind == "contains" else "fall"
    return None


def find_branch(g, call_ea, jumps, call_eas):
    n, steps = call_ea, 0
    while steps < MAX_WALK:
        nxt = [s for s in g.succ[n] if s != EXIT]
        if len(nxt) != 1:
            return None
        n = nxt[0]
        steps += 1
        if n in jumps:
            return n
        if n in call_eas:
            return None
    return None


def analyse_function(prog, start):
    fn = prog.funcs[start]
    g = prog.graph(start)
    jumps = dict((hx(j[0]), j) for j in fn["cond_jumps"])
    call_eas = set(hx(c["ea"]) for c in fn["calls"])
    rows = []
    for c in fn["calls"]:
        ea = hx(c["ea"])
        api = pp_core.normalize_name(c["target"]) if not c.get("local") else None
        kind, via, words, role = None, "direct", [], "command"
        if api in pp_core.COMPARES:
            kind = pp_core.COMPARES[api][0]
            words = [t for a in constant_args(c) for t in texts(a)]
            if not words:                                   # words built at run time (stack string, buffer): take what reaches the call
                words = [t for a in c["args"] for t in texts(a)]
            if any(field_cue(a) for a in c["args"]):
                role = "field"
        elif c.get("local"):
            hk = prog.helper_kind(hx(c["local"]))
            if hk:
                kind, via = "contains", "helper:" + prog.funcs[hx(c["local"])]["name"]
                words = [t for a in constant_args(c) for t in texts(a)]
                role = "field" if hk == "field" else "command"
        if kind is None:
            continue
        # log text and the quote pattern itself are not words of the reply
        words = [w for w in words if "\n" not in w and '"%s"' not in w and '\\"%s\\"' not in w]
        if any(w.startswith('"') for w in words):
            role = "field"
        if not words:
            continue
        row = {"function": fn["name"], "compare_ea": c["ea"], "api": c["target"], "kind": kind, "via": via, "role": role,
               "words": sorted(set(words)), "status": "linked", "actions": []}
        x = find_branch(g, ea, jumps, call_eas)
        if x is None:
            row["status"] = "unlinked: no conditional jump uses the result"
            rows.append(row)
            continue
        _, m, target, fall = jumps[x]
        side = match_side(m, kind)
        if side is None:
            row["status"] = "unlinked: jump %s is not a zero test" % m
            rows.append(row)
            continue
        succ_match = hx(target) if side == "taken" else hx(fall)
        if succ_match not in g.succ:
            row["status"] = "unlinked: matched side leaves the function"
            rows.append(row)
            continue
        region = g.region(x, succ_match)
        row["branch_ea"] = "0x%x" % x
        row["match_side"] = side
        row["region_size"] = len(region)
        row["_region"], row["_cmp"], row["_fstart"], row["_callees"] = region, ea, start, set()
        for rc in fn["calls"]:
            if hx(rc["ea"]) not in region:
                continue
            if rc.get("local"):
                row["_callees"].add(hx(rc["local"]))
                row["actions"] += prog.call_actions_via_local(rc, hx(rc["local"]))
            else:
                a = make_action(rc, fn["calls"], pp_core.normalize_name(rc["target"]))
                if a:
                    row["actions"].append(a)
        rows.append(row)
    return rows, g.notes


def callee_closure(prog, starts):
    """All local functions reachable by calls from the given function starts (including them)."""
    seen, stack = set(), list(starts)
    while stack:
        f = stack.pop()
        if f in seen or f not in prog.funcs:
            continue
        seen.add(f)
        stack.extend(hx(c["local"]) for c in prog.funcs[f]["calls"] if c.get("local"))
    return seen


def attach_nesting(prog, rows):
    """A word nested inside another word's matched side owns the actions of its own matched side ("specific word wins"):
    `action` == "write_file" inside `"action" found` -> the action belongs to write_file, not to the outer test.
    Nested = the inner comparison lies in the outer's matched region, or inside a helper the matched region calls.
    The outer word keeps a "chained" entry: a verb followed by one of the inner words (OPEN + notepad, start_process + calc)."""
    linked = [r for r in rows if r["status"] == "linked" and "_region" in r]
    for outer in linked:
        reach = callee_closure(prog, outer["_callees"])
        owners = {}                                       # action address -> words of the nested comparisons that own it
        for inner in linked:
            if inner is outer or inner["role"] != "command":
                continue
            inside = inner["_fstart"] == outer["_fstart"] and inner["_cmp"] in outer["_region"]
            if inside or inner["_fstart"] in reach:
                if outer["role"] == "command":                  # a JSON field lookup is a gate every reply passes, not a verb
                    inner.setdefault("after", [])
                    inner["after"] = sorted(set(inner["after"]) | set(outer["words"]))   # inner word only works after the outer word
                for a in inner["actions"]:
                    owners.setdefault(a["ea"], set()).update(inner["words"])
        if owners:
            outer["chained"] = [{"action": a, "needs": sorted(owners[a["ea"]])} for a in outer["actions"] if a["ea"] in owners]
            outer["actions"] = [a for a in outer["actions"] if a["ea"] not in owners]
    for r in rows:
        for k in ("_region", "_cmp", "_fstart", "_callees"):
            r.pop(k, None)


def analyse(dump):
    prog = Program(dump)
    rows, notes = [], []
    for start in sorted(prog.funcs):
        r, n = analyse_function(prog, start)
        rows += r
        notes += ["%s: %s" % (prog.funcs[start]["name"], x) for x in n]
    attach_nesting(prog, rows)
    return {"sample": dump["sample"], "rows": rows, "notes": notes, "failed_functions": dump.get("failed_functions", [])}


def pairs(result):
    """Flat (word, action type, targets) list, one entry per word and distinct action."""
    out, seen = [], set()
    for r in result["rows"]:
        if r["status"] != "linked" or r.get("role") != "command":     # JSON field lookups are gates, not reply words
            continue
        for a in r["actions"]:
            for w in r["words"]:
                key = (w, a["type"], tuple(a["targets"]), r["kind"], tuple(r.get("after", [])))
                if key not in seen:
                    seen.add(key)
                    out.append({"word": w, "kind": r["kind"], "type": a["type"], "targets": a["targets"],
                                "concrete": a.get("concrete", a["targets"]), "dynamic": a["dynamic"],
                                "via": a["via"], "function": r["function"], "needs": [], "after": r.get("after", [])})
        for ch in r.get("chained", []):                    # verb + argument: OPEN followed by notepad / calc
            a = ch["action"]
            for w in r["words"]:
                key = (w, a["type"], tuple(a["targets"]), r["kind"], tuple(ch["needs"]))
                if key not in seen:
                    seen.add(key)
                    out.append({"word": w, "kind": r["kind"], "type": a["type"], "targets": a["targets"],
                                "concrete": a.get("concrete", a["targets"]), "dynamic": a["dynamic"],
                                "via": a["via"], "function": r["function"], "needs": ch["needs"], "after": r.get("after", [])})
    return out


# ---------------------------------------------------------------------------
# synthetic self-test (no IDA, no files)
# ---------------------------------------------------------------------------
def _call(ea, target, args=None, local=None):
    return {"ea": "0x%x" % ea, "target": target, "local": "0x%x" % local if local else None, "args": args or []}


def _arg(i, texts_, kinds=("str",)):
    return {"index": i, "strings": [{"text": t, "how": "direct"} for t in texts_], "kinds": list(kinds), "imm": []}


def selftest():
    # if (strstr(reply,"A")) CreateProcess("notepad.exe"); else if (strstr(reply,"B")) CreateProcess("calc.exe");
    fn = {"name": "handle", "start": "0x10", "n_insns": 11,
          "insns": ["0x%x" % a for a in (0x10, 0x11, 0x12, 0x13, 0x14, 0x20, 0x21, 0x22, 0x23, 0x30)],
          "edges": [["0x10", "0x11"], ["0x11", "0x12"], ["0x12", "0x13"], ["0x12", "0x20"], ["0x13", "0x14"], ["0x14", "0x30"],
                    ["0x20", "0x21"], ["0x21", "0x22"], ["0x22", "0x23"], ["0x22", "0x30"], ["0x23", "0x30"]],
          "cond_jumps": [["0x12", "jz", "0x20", "0x13"], ["0x22", "jz", "0x30", "0x23"]], "rets": ["0x30"],
          "calls": [_call(0x10, "strstr", [_arg(0, [], ("param",)), _arg(1, ["A"])]),
                    _call(0x13, "CreateProcessA", [_arg(1, ["notepad.exe"])]),
                    _call(0x20, "strstr", [_arg(0, [], ("param",)), _arg(1, ["B"])]),
                    _call(0x23, "CreateProcessA", [_arg(1, ["calc.exe"])])]}
    res = analyse({"sample": "T", "functions": [fn]})
    got = dict((p["word"], p["targets"]) for p in pairs(res))
    assert got == {"A": ["notepad.exe"], "B": ["calc.exe"]}, got

    # strcmp (zero = match) with jnz skipping the action, and the action inside a local helper called with a literal
    helper = {"name": "launch", "start": "0x100", "n_insns": 2, "insns": ["0x100", "0x101"], "edges": [["0x100", "0x101"]],
              "cond_jumps": [], "rets": ["0x101"],
              "calls": [dict(_call(0x100, "CreateProcessA", [{"index": 1, "strings": [{"text": "notepad.exe", "how": "via_param"},
                                                                                      {"text": "calc.exe", "how": "via_param"}],
                                                              "kinds": ["str"], "imm": []}]))]}
    main = {"name": "run", "start": "0x10", "n_insns": 6, "insns": ["0x%x" % a for a in (0x10, 0x11, 0x12, 0x13, 0x14, 0x15)],
            "edges": [["0x10", "0x11"], ["0x11", "0x12"], ["0x12", "0x13"], ["0x12", "0x15"], ["0x13", "0x14"], ["0x14", "0x15"]],
            "cond_jumps": [["0x12", "jnz", "0x15", "0x13"]], "rets": ["0x15"],
            "calls": [_call(0x10, "lstrcmpA", [_arg(0, [], ("param",)), _arg(1, ["GO"])]),
                      _call(0x13, "launch", [_arg(0, ["calc.exe"])], local=0x100)]}
    res = analyse({"sample": "T2", "functions": [helper, main]})
    got = [(p["word"], p["targets"], p["via"]) for p in pairs(res)]
    assert got == [("GO", ["calc.exe"], "callee:launch")], got

    # a comparison whose result is not used by a jump must be reported unlinked, never guessed
    lone = {"name": "f", "start": "0x10", "n_insns": 2, "insns": ["0x10", "0x11"], "edges": [["0x10", "0x11"]], "cond_jumps": [],
            "rets": ["0x11"], "calls": [_call(0x10, "strstr", [_arg(0, [], ("param",)), _arg(1, ["X"])])]}
    res = analyse({"sample": "T3", "functions": [lone]})
    assert res["rows"][0]["status"].startswith("unlinked") and not pairs(res)
    # dead code after a return must not be attributed to a matched side
    dead = dict(fn)
    dead["insns"] = fn["insns"] + ["0x40"]
    dead["edges"] = fn["edges"] + [["0x40", "0x30"]]
    dead["calls"] = fn["calls"] + [_call(0x40, "CreateProcessA", [_arg(1, ["evil.exe"])])]
    res = analyse({"sample": "T4", "functions": [dead]})
    assert all("evil.exe" not in p["targets"] for p in pairs(res)), pairs(res)
    # a JSON key lookup (quoted pattern built with "%s") is a field, not a command word; a logging helper that only calls
    # printf is not a comparison wrapper; a word nested in an outer match owns its own action
    lookup = {"name": "json_get", "start": "0x200", "n_insns": 2, "insns": ["0x200", "0x201"], "edges": [["0x200", "0x201"]],
              "cond_jumps": [], "rets": ["0x201"],
              "calls": [_call(0x200, "strstr", [_arg(0, [], ("param",)),
                                                {"index": 1, "kinds": ["buf"], "imm": [],
                                                 "strings": [{"text": '"%s"', "how": "via_buffer(wsprintfA)"},
                                                             {"text": "action", "how": "via_param"}]}])]}
    logf = {"name": "log", "start": "0x300", "n_insns": 2, "insns": ["0x300", "0x301"], "edges": [["0x300", "0x301"]],
            "cond_jumps": [], "rets": ["0x301"], "calls": [_call(0x300, "printf", [])]}
    mn = {"name": "main", "start": "0x10", "n_insns": 12,
          "insns": ["0x%x" % a for a in (0x10, 0x11, 0x12, 0x13, 0x14, 0x15, 0x16, 0x17, 0x18, 0x19, 0x1a, 0x1b)],
          "edges": [["0x10", "0x11"], ["0x11", "0x12"], ["0x12", "0x13"], ["0x12", "0x1b"], ["0x13", "0x14"], ["0x14", "0x15"],
                    ["0x15", "0x16"], ["0x16", "0x17"], ["0x16", "0x1b"], ["0x17", "0x18"], ["0x18", "0x1b"],
                    ["0x19", "0x1a"], ["0x1a", "0x1b"]],
          "cond_jumps": [["0x12", "jz", "0x1b", "0x13"], ["0x16", "jnz", "0x1b", "0x17"]], "rets": ["0x1b"],
          "calls": [_call(0x10, "json_get", [_arg(0, [], ("buf",)), _arg(1, ["action"])], local=0x200),
                    _call(0x13, "log", [_arg(0, ["started"])], local=0x300),
                    _call(0x14, "lstrcmpA", [_arg(0, [], ("buf",)), _arg(1, ["go"])]),
                    _call(0x15, "lstrcmpA", [_arg(0, [], ("buf",)), _arg(1, ["go"])]),
                    _call(0x17, "CreateProcessA", [_arg(1, ["calc.exe"])])]}
    # (the nested comparison at 0x15 is followed by jnz at 0x16; its action at 0x17)
    res = analyse({"sample": "T5", "functions": [lookup, logf, mn]})
    roles = dict((tuple(r["words"]), r["role"]) for r in res["rows"])
    assert roles.get(("action",)) == "field", roles
    assert not any("started" in r["words"] for r in res["rows"]), "logging helper counted as a comparison"
    assert [(p["word"], p["targets"]) for p in pairs(res)] == [("go", ["calc.exe"])], pairs(res)
    print("selftest OK (5 synthetic programs)")


if __name__ == "__main__":
    if "--selftest" in sys.argv:
        selftest()
        sys.exit(0)
    # optional:  --dumps <folder with *_cfg.json>  --out <folder for the tables>   (default: results/cfg -> results/reply_action)
    if "--dumps" in sys.argv:
        DUMPS = os.path.abspath(sys.argv[sys.argv.index("--dumps") + 1])
    if "--out" in sys.argv:
        OUT = os.path.abspath(sys.argv[sys.argv.index("--out") + 1])
    os.makedirs(OUT, exist_ok=True)
    md = ["# Static reply -> action tables (generated by `final/reply_action_table.py`)", ""]
    for path in sorted(glob.glob(os.path.join(DUMPS, "*_cfg.json")), key=lambda p: int(os.path.basename(p)[1:].split("_")[0])):
        with open(path, encoding="utf-8") as f:
            dump = json.load(f)
        res = analyse(dump)
        res["pairs"] = pairs(res)
        with open(os.path.join(OUT, dump["sample"] + ".json"), "w", encoding="utf-8") as f:
            json.dump(res, f, indent=1)
        cmd_rows = [r for r in res["rows"] if r.get("role") == "command"]
        fields = sorted(set(w for r in res["rows"] if r.get("role") == "field" for w in r["words"]))
        unlinked = [r for r in cmd_rows if r["status"] != "linked"]
        md.append("## %s  (%d reply comparison(s): %d linked, %d unlinked; %d pair(s); JSON field lookups: %s)" % (
            dump["sample"], len(cmd_rows), len(cmd_rows) - len(unlinked), len(unlinked), len(res["pairs"]),
            ", ".join(fields) or "none"))
        for p in res["pairs"]:
            md.append("- `%s`%s%s (%s) -> %s %s%s" % (
                p["word"], " + one of {" + ", ".join(p["needs"]) + "}" if p["needs"] else "",
                " [after {" + ", ".join(p["after"]) + "}]" if p.get("after") else "", p["kind"], p["type"],
                p["targets"] or "<dynamic>", "  [" + p["via"] + "]" if p["via"] != "direct" else ""))
        for r in unlinked:
            md.append("- unlinked `%s` in %s: %s" % ("`, `".join(r["words"]), r["function"], r["status"]))
        md.append("")
    with open(os.path.join(OUT, "report.md"), "w", encoding="utf-8") as f:
        f.write("\n".join(md) + "\n")
    print("\n".join(md))
