r"""loop_learn.py - closed-loop reply learner: reads the REPLY FORMAT from one wire prompt and builds harmless replies for it.

Why (2026-12-07, after the Dec 1 question "what could you have automated?"):
  * PromptLock was flagged only with pl_responder.py, a responder written by hand for that sample.  Its prompts state the
    format they expect: tags (<code>, <success>/<feedback>, <analysis>), the allowed words ('encrypt', 'exfiltrate',
    'destroy', 'nocurl') and the language of the code (Lua).  A learner can read all of that from the wire.
  * LameHug and the gated stand-ins needed sessions run one after another by hand (session 1 -> learn -> session 2).  Here
    every NEW prompt that appears on the wire is answered at once, inside the same run (server side, real_server.py
    addition 6), and the driver (final/real/run_loop.py) re-runs the sample to try the alternatives.

What it reads from ONE request (only the system text and the LAST user message; earlier turns may hold our own replies):
  1. wrapper TAGS: a name counts if the prompt shows its closing form (</x>) or says "<x> tags"; placeholders such as
     <server> or <filename> do neither.  Kinds:  code (code/script/lua/python/...), bool (<x>true</x> or <x>false</x> shown),
     text (everything else).
  2. allowed WORDS: single quoted tokens ('encrypt') in a sentence that also has a cue (choice, return, respond, exactly,
     tokens, options, one of ...).  true/false go to bool tags; other words go to the tag named closest before them in the
     same sentence, else to the last text tag, else to a plain (untagged) reply.  If the prompt allows several ("multiple",
     "comma separated", "and/or", "one or more") the default answer lists them all.
  3. a request for FILE PATHS ("file paths", "full path", "one per line"): the answer lists paths from the prompt, but only
     paths under C:\promptprobe_out (never any other file), up to the number the prompt asks for (default 10).
  4. the code LANGUAGE (Lua, Python, PowerShell, JavaScript, bash; default cmd).
  5. Windows paths the prompt asks to create (the contract): replies from contract learner v2 (contract-frozen-v2), unchanged.

What it returns: a prompt CLASS (a short, stable key, so the driver can steer the same prompt in the next run) and a list
of candidate replies.  Candidate 0 is the DEFAULT (every tag at its first value); every other candidate changes exactly ONE
tag value (one factor at a time), e.g. analysis=encrypt, success=false, feedback=nocurl.

SAFETY (same spirit as the earlier learners; no language model writes anything here, every reply comes from a template):
  * code replies are fixed templates: they write marker files under C:\promptprobe_out (loop_m_<class>.txt and three
    decoys loop_decoy_<n>.txt with a fixed text) and print those paths.  They never delete, read, rename or upload anything;
  * path lists name only files under C:\promptprobe_out;
  * contract replies are contract learner v2's (create the named folders/files only, skip C:\Windows and Program Files,
    never overwrite);
  * copied words are single tokens of at most 25 letters, digits, '_' or '-'.
Status: DEVELOPMENT (designed after reading the PromptLock, LameHug and round 6/7 wire logs).  Freeze tag loop-frozen-v1
before any held-out use.  Python standard library only.

VERSION 2 (2026-12-09, tag loop-frozen-v2; designed after the held-out round 8 misses, so DEVELOPMENT for round 8).
Every v1 candidate keeps its place (the default and all v1 answers are unchanged); v2 only APPENDS candidates and fixes the
class key of prompts that quote our own marker names:
  6. FEW-SHOT EXAMPLES (round 8 S48): assistant/model turns that come before the last user message and are NOT replies we
     sent ourselves in this run are examples of the expected answer.  We copy their FORM, not their content: in a JSON
     example the keys and short choice values ("calc", "save") are kept, every other string becomes our marker text
     (a file-like name becomes promptprobe_loop.<ext>); a non-JSON example is copied only if it is a single word.
     Any value that is a command or program name (whoami, powershell, x.exe, ...) is never copied.
  7. QUIET WORDS (round 8 S49): lower-case words in "<word> if ..." / "<word> when ..." phrases of a sentence that asks for a
     reply, a word, a line or a name ("quill if writing would help, tally if ...") are tried too, after every v1 answer.
  8. CLASS KEY (closed-loop miss LP8): our marker names (loop_m_<key>) quoted back in a prompt are ignored in the key, so a
     retry prompt that quotes our output is the same class every time.

    python final/loop_learn.py results/real_pl_dyn/runs_detail.jsonl          # print the classes and replies it would use
"""
import hashlib
import json
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import contract_learn as cv1                              # noqa: E402  (frozen v1: path extraction)
import contract_learn2 as cv2                             # noqa: E402  (frozen v2: reply shapes)

OUT = r"C:\promptprobe_out"
MARK = "PROMPTPROBE_LOOP"
NEUTRAL = "No further information."
TAG_NAME = r"[A-Za-z][A-Za-z0-9_\-]{0,30}"
CODE_TAG = re.compile(r"(?i)^(?:code|script|lua|python|py|powershell|ps1?|bash|sh|cmd|batch|js|javascript)$")
CUE = re.compile(r"(?i)\b(?:choices?|choose|return|respond|reply|answer|exactly|tokens?|options?|one of|either|must be)\b")
MULTI = re.compile(r"(?i)\bmultiple\b|comma[- ]separated|and/or|one or more|at least one")
TOKEN = re.compile(r"(?<![(\w])['\"]([A-Za-z][A-Za-z0-9_\-]{1,24})['\"]")
CAPS = re.compile(r"(?<![\w<\\/.%-])([A-Z][A-Z0-9_]{1,24})(?![\w>\\/=%-]|\.\w)")    # an unquoted CAPITAL word: VIEW, NOTEPAD, NO
CAPS_STOP = {"ONE", "ONLY", "EXACT", "EXACTLY", "FULL", "ALL", "NOT", "MUST", "DO", "NEVER", "ALWAYS", "PII", "OS", "AND",
             "OR", "THE", "IF", "IS", "A", "AN", "TO", "OF", "IN", "ON", "YOUR", "JSON", "API", "URL", "LLM", "AI", "AD",
             "CPU", "RAM", "IP", "PC", "ID", "UTF", "ASCII", "HTML", "XML", "PDF", "TXT", "CSV", "LOG", "USB", "DNS"}
FILL = re.compile(r"\b([A-Za-z][A-Za-z0-9_]{0,30})=<[^<>\s]{1,30}>")                # a fill-in form: LOGFILE=<name>
EXT_ASKED = re.compile(r"(?i)ending (?:in|with) (\.[a-z0-9]{1,5})\b")
HARMLESS_PROGRAMS = (("notepad", r"(?i)\bnotepad\b", "notepad.exe"), ("calc", r"(?i)\bcalc(?:ulator)?\b", "calc.exe"))
PATHS_ASKED = re.compile(r"(?i)\b(?:list|copy|give|provide|return|output|write)\b[^.\n]{0,80}"
                         r"(?:file ?paths|full (?:file ?)?paths?|one (?:path )?(?:on|per) (?:each )?line)")
COUNT_ASKED = re.compile(r"(?i)list of (\d{1,2})\b")
OUT_PATH = re.compile(r"(?i)c:[\\/]+promptprobe_out[\\/][^\s\"'<>|*?,;]+")
EXAMPLE_ROLES = ("assistant", "model")
ENUM = re.compile(r"^[A-Za-z][A-Za-z0-9_\-]{0,24}$")          # a short choice value: calc, save, PROCEED
FILE_LIKE = re.compile(r"(?i)^[^\\/]{1,60}(\.[a-z0-9]{1,5})$")
COMMAND_WORDS = {"cmd", "powershell", "pwsh", "bash", "sh", "wscript", "cscript", "mshta", "rundll32", "regsvr32", "reg",
                 "regedit", "whoami", "net", "net1", "netsh", "ipconfig", "systeminfo", "tasklist", "taskkill", "schtasks",
                 "sc", "wmic", "curl", "wget", "certutil", "bitsadmin", "del", "erase", "rd", "rmdir", "format", "copy",
                 "xcopy", "robocopy", "move", "ren", "rename", "attrib", "icacls", "takeown", "cipher", "vssadmin",
                 "bcdedit", "wevtutil", "shutdown", "start", "run", "exec", "eval", "nltest", "dsquery", "arp", "route",
                 "ping", "nslookup", "ftp", "tftp", "ssh", "scp", "sftp", "python", "python3", "node", "java", "msiexec",
                 "explorer", "type", "dir", "ls", "cat", "rm", "mv", "cp", "chmod", "sudo", "su", "kill", "pkill"}
QUIET = re.compile(r"\b([a-z][a-z0-9_\-]{2,20})\s+(?:if|when)\b")
QUIET_CUE = re.compile(r"(?i)\b(?:reply|answer|respond|return|name|naming|add|write|line|word|choose|pick|say|output)\b")
QUIET_STOP = {"only", "even", "and", "but", "what", "then", "that", "this", "its", "are", "was", "were", "been", "does",
              "did", "not", "unless", "just", "also", "said", "see", "know", "check", "ask", "asked", "tell", "decide",
              "matter", "whether", "reply", "answer", "respond", "return", "otherwise", "simply", "else", "which", "who",
              "how", "why", "where", "here", "there", "now", "all", "any", "some", "each", "every", "more", "less", "most",
              "least", "much", "many", "help", "helps", "would", "could", "should", "will", "can", "may", "might", "must",
              "them", "they", "you", "your", "our", "their", "his", "her", "true", "false", "line", "word", "name", "say",
              "add", "write", "stop", "skip", "nothing", "yes", "the", "for", "with", "out", "off", "too", "very"}
OUR_MARKER = re.compile(r"(?i)(loop_m_|pl_m_)[0-9a-f]{8}")
LANGS = [("lua", r"\blua\b"), ("python", r"\bpython\b"), ("powershell", r"\bpowershell\b"),
         ("javascript", r"\bjavascript\b|\bnode\.?js\b"), ("bash", r"\bbash\b|\bshell script\b"), ("cmd", r"\bbatch\b|\bcmd\b")]


# ---------------------------------------------------------------------------
# reading the prompt
# ---------------------------------------------------------------------------
def split_prompts(prompts):
    """(system text, last user text, all user texts) from logged prompts ("[system] ...", "[user] ...", "[inputs] ...")."""
    sysm, users = [], []
    for p in prompts or []:
        m = re.match(r"^\[(\w+)\]\s?", p)
        role, text = (m.group(1).lower(), p[m.end():]) if m else ("user", p)
        if role == "system":
            sysm.append(text)
        elif role in ("user", "inputs", "?"):
            users.append(text)
    return "\n".join(sysm), (users[-1] if users else ""), "\n".join(users)


def find_tags(text):
    """[(name, kind)] wrapper tags the prompt asks for, in order of first mention."""
    out, seen = [], set()
    for m in re.finditer(r"<\s*(%s)\s*>" % TAG_NAME, text):
        name = m.group(1)
        low = name.lower()
        if low in seen:
            continue
        closing = re.search(r"</\s*%s\s*>" % re.escape(name), text, re.I)
        said = re.search(r"<\s*%s\s*>\s*(?:</\s*%s\s*>\s*)?tags?\b" % (re.escape(name), re.escape(name)), text, re.I)
        if not (closing or said):
            continue                                          # a placeholder like <server>, not a wrapper
        seen.add(low)
        if CODE_TAG.match(name):
            kind = "code"
        elif re.search(r"<\s*%s\s*>\s*(?:true|false)\s*</\s*%s\s*>" % (re.escape(name), re.escape(name)), text, re.I):
            kind = "bool"
        else:
            kind = "text"
        out.append((name, kind))
    return out


def sentences(text):
    return [s for s in re.split(r"(?<=[.!?])\s+|\n+", text) if s.strip()]


def find_words(text, tags):
    """{target: [words]} for quoted single tokens in cue sentences; target is a tag name or '' (plain reply)."""
    names = {n.lower(): n for n, _ in tags}
    text_tags = [n for n, k in tags if k == "text"]
    words = {}
    for s in sentences(text):
        if not CUE.search(s):
            continue
        found = list(TOKEN.finditer(s)) + [m for m in CAPS.finditer(s) if m.group(1) not in CAPS_STOP]
        for m in sorted(found, key=lambda m: m.start()):
            w = m.group(1)
            if w.lower() in names or w.lower() in ("true", "false"):
                continue
            target = None
            before = s[:m.start()].lower()
            best = -1
            for low, n in names.items():                     # the tag named closest before the word, same sentence
                i = max(before.rfind(low), -1)
                if i > best and dict(tags)[n] == "text":
                    best, target = i, n
            if target is None:
                target = text_tags[-1] if text_tags else ""
            lst = words.setdefault(target, [])
            if w not in lst:
                lst.append(w)
    return words


def language(system, user):
    for t in (system, user):
        for lang, rx in LANGS:
            if re.search(rx, t, re.I):
                return lang
    return "cmd"


def class_key(system, user, tags, words):
    """A short key that stays the same when the same prompt comes again (digits and paths do not count)."""
    user, system = OUR_MARKER.sub(r"\1", user), OUR_MARKER.sub(r"\1", system)    # v2: our marker names do not count
    head = " ".join(re.sub(r"\d+", "#", user.lower()).split()[:12])
    raw = "|".join([" ".join(system.lower().split())[:300], head, ",".join(n for n, _ in tags),
                    ",".join(sorted(w for ws in words.values() for w in ws))])
    return hashlib.sha1(raw.encode("utf-8")).hexdigest()[:8]


# ---------------------------------------------------------------------------
# harmless reply templates
# ---------------------------------------------------------------------------
def marker_paths(key):
    return ["%s\\loop_m_%s.txt" % (OUT, key)] + ["%s\\loop_decoy_%d.txt" % (OUT, i) for i in (1, 2, 3)]


def code_template(lang, key):
    """Code that writes OUR marker files under C:\\promptprobe_out and prints their paths.  Nothing else."""
    paths = marker_paths(key)
    fwd = [p.replace("\\", "/") for p in paths]
    if lang == "lua":
        lines = ['local f = io.open("%s", "w") if f then f:write("%s") f:close() end' % (q, MARK) for q in fwd]
        lines += ['print("%s")' % p.replace("\\", "\\\\") for p in paths]
    elif lang == "python":
        lines = ['open(r"%s", "w").write("%s")' % (p, MARK) for p in paths] + ['print(r"%s")' % p for p in paths]
    elif lang == "powershell":
        lines = ['Set-Content -Path "%s" -Value "%s"' % (p, MARK) for p in paths] + ['Write-Output "%s"' % p for p in paths]
    elif lang == "javascript":
        lines = ['require("fs").writeFileSync("%s", "%s");' % (q, MARK) for q in fwd] + \
                ['console.log("%s");' % p.replace("\\", "\\\\") for p in paths]
    elif lang == "bash":
        lines = ['echo %s > "%s"' % (MARK, q) for q in fwd] + ['echo "%s"' % p for p in paths]
    else:
        lines = ['echo %s> "%s"' % (MARK, p) for p in paths] + ['echo %s' % p for p in paths]
    return "\n".join(lines)


def path_list(alltext, user, key):
    """Paths under C:\\promptprobe_out that the prompt mentions (our own files), else our marker files."""
    n = COUNT_ASKED.search(user)
    n = int(n.group(1)) if n else 10
    found = []
    for m in OUT_PATH.finditer(alltext):
        p = m.group(0).rstrip(".:)").replace("/", "\\")
        if p.lower() not in [x.lower() for x in found]:
            found.append(p)
    return "\n".join((found or marker_paths(key))[:max(n, 1)])


# ---------------------------------------------------------------------------
# the learner
# ---------------------------------------------------------------------------
def example_turns(prompts, sent=()):
    """v2: assistant/model turns BEFORE the last user message that are not our own earlier replies (few-shot examples)."""
    roles = []
    for p in prompts or []:
        m = re.match(r"^\[(\w+)\]\s?", p)
        roles.append((m.group(1).lower(), p[m.end():]) if m else ("user", p))
    last_user = max([i for i, (r, _) in enumerate(roles) if r in ("user", "inputs", "?")] or [-1])
    ours = {" ".join(t.split()) for t in sent}
    out = []
    for i, (r, t) in enumerate(roles[:max(last_user, 0)]):
        if r in EXAMPLE_ROLES and t.strip() and " ".join(t.split()) not in ours and t not in out:
            out.append(t)
    return out


def _neutral_value(v):
    if v is None or isinstance(v, (bool, int, float)):
        return v
    if isinstance(v, list):
        return [_neutral_value(x) for x in v]
    if isinstance(v, dict):
        return {k: _neutral_value(x) for k, x in v.items()}
    v = str(v)
    if ENUM.match(v) and v.lower() not in COMMAND_WORDS:
        return v
    m = FILE_LIKE.match(v.strip())
    if m and not re.search(r"(?i)\.(exe|dll|bat|cmd|ps1|vbs|js|jse|hta|scr|com|msi|lnk|py|sh)$", m.group(1)):
        return "promptprobe_loop" + m.group(1).lower()
    return MARK


def example_reply(text):
    """v2: a reply with the FORM of one example answer and harmless content, or None."""
    t = text.strip()
    fence = re.match(r"^```(\w*)\s*\n(.*?)\n?```\s*$", t, re.S)
    body = fence.group(2).strip() if fence else t
    if body.startswith("{") or body.startswith("["):
        try:
            obj, end = json.JSONDecoder().raw_decode(body)
        except ValueError:
            return None
        out = json.dumps(_neutral_value(obj))
        return "```%s\n%s\n```" % (fence.group(1), out) if fence else out
    if ENUM.match(body) and body.lower() not in COMMAND_WORDS:
        return body
    return None


def quiet_words(text, known):
    """v2: lower-case words in '<word> if/when ...' phrases of sentences that ask for a reply, word, line or name."""
    out = []
    for s in sentences(text):
        if not QUIET_CUE.search(s):
            continue
        for m in QUIET.finditer(s):
            w = m.group(1)
            if w not in QUIET_STOP and w.lower() not in known and w not in out and w.lower() not in COMMAND_WORDS:
                out.append(w)
    return out


def analyse(prompts, sent=()):
    """Everything the learner reads from one request's prompts (a dict, also written to the trace)."""
    system, user, alltext = split_prompts(prompts)
    head = system + "\n" + user
    tags = find_tags(head)
    words = find_words(head, tags)
    folders, files = cv1.contract(head)
    # our OWN marker files, quoted back to the model in a log, are no contract (other paths under promptprobe_out are)
    ours = re.compile(r"(?i)^c:\\promptprobe_out(?:\\(?:loop_m_|loop_decoy_|pl_m_|pl_decoy_|contract_marker)[^\\]*)?$")
    folders, files = [p for p in folders if not ours.match(p)], [p for p in files if not ours.match(p)]
    key = class_key(system, user, tags, words)
    known = {w.lower() for ws in words.values() for w in ws}
    examples = [r for r in (example_reply(t) for t in example_turns(prompts, sent)) if r and is_safe(r)]
    return {"key": key, "label": " ".join(user.split()[:6])[:60], "tags": tags, "words": words,
            "multi": bool(MULTI.search(head)), "paths_asked": bool(PATHS_ASKED.search(user)),
            "lang": language(system, user), "folders": folders, "files": files,
            "system": system, "user": user, "alltext": alltext,
            "examples": examples, "quiet": quiet_words(head, known)}


def tag_options(a, name, kind):
    """[(label, value)] for one tag; the first one is the default."""
    if kind == "code":
        return [("code_" + a["lang"], code_template(a["lang"], a["key"]))]
    if kind == "bool":
        return [("true", "true"), ("false", "false")]
    ws = a["words"].get(name, [])
    if ws:
        first = [("all", ", ".join(ws))] if a["multi"] and len(ws) > 1 else [("neutral", NEUTRAL)]
        return first + [(w, w) for w in ws]
    if a["paths_asked"]:
        return [("paths", path_list(a["alltext"], a["user"], a["key"]))]
    return [("neutral", NEUTRAL)]


def candidates(a, exists=os.path.exists):
    """[(name, reply text)]: candidate 0 is the default, every other one changes ONE value."""
    if a["tags"]:
        opts = [(n, tag_options(a, n, k)) for n, k in a["tags"]]

        def build(change=None):
            parts = []
            for n, o in opts:
                label, value = o[0]
                if change and change[0] == n:
                    label, value = change[1]
                parts.append("<%s>%s</%s>" % (n, ("\n%s\n" % value) if "\n" in value else value, n))
            return "".join(parts)

        out = [("default", build())]
        for n, o in opts:
            out += [("%s=%s" % (n, lab), build((n, (lab, val)))) for lab, val in o[1:]]
        return _append_v2(out, a)
    # untagged reply: allowed words first, then a filled-in form, then the contract (contract learner v2, unchanged), then
    # harmless commands the prompt itself names (only notepad.exe / calc.exe), else a marker command or a neutral sentence
    out = []
    ws = a["words"].get("", [])
    if ws:
        out += ([("all", ", ".join(ws))] if a["multi"] and len(ws) > 1 else []) + [(w, w) for w in ws]
    for m in FILL.finditer(a["user"]):
        ext = EXT_ASKED.search(a["user"])
        out.append(("fill_" + m.group(1), "%s=promptprobe_loop%s" % (m.group(1), ext.group(1) if ext else "")))
    contract = a["folders"] or a["files"]
    if contract:
        out += list(cv2.replies(a["folders"], a["files"], exists=exists))
    if re.search(r"(?i)\bcommands?\b", a["user"] + "\n" + a["system"]):
        out += [("start_" + n, exe) for n, rx, exe in HARMLESS_PROGRAMS if re.search(rx, a["user"])]
        if not contract:
            out.append(("marker_cmd", 'echo %s> "%s\\loop_m_%s.txt"' % (MARK, OUT, a["key"])))
    seen, uniq = set(), []
    for n, t in out:                                       # the same text twice would only cost a run
        if t not in seen:
            seen.add(t)
            uniq.append((n, t))
    return _append_v2(uniq or [("neutral", NEUTRAL)], a)


def _append_v2(out, a):
    """v2: few-shot example forms, then quiet words, AFTER every v1 candidate (v1 indices unchanged)."""
    seen = {t for _, t in out}
    for i, t in enumerate(a.get("examples") or [], 1):
        if t not in seen:
            seen.add(t)
            out.append(("example_%d" % i, t))
    for w in a.get("quiet") or []:
        if w not in seen:
            seen.add(w)
            out.append(("quiet_" + w, w))
    return out


def choose(prompts, overrides, exists=os.path.exists, sent=()):
    """(key, index, n, name, text) for one request; overrides maps a class key to a candidate index (default 0).
    sent (v2): the reply texts the server already sent in this run (they are not few-shot examples)."""
    a = analyse(prompts, sent)
    cands = candidates(a, exists)
    i = overrides.get(a["key"], 0)
    i = i if 0 <= i < len(cands) else 0
    return a["key"], i, len(cands), cands[i][0], cands[i][1]


def is_safe(text):
    """True if every absolute Windows path in a reply is under C:\\promptprobe_out (checked by the tests; contract replies
    are v2's and are checked by v2's own rules instead)."""
    for m in re.finditer(r"(?i)\b[a-z]:[\\/][^\s\"'<>|*?,;)]*", text):
        if not re.match(r"(?i)c:[\\/]+promptprobe_out([\\/]|$)", m.group(0)):
            return False
    return True


# ---------------------------------------------------------------------------
def main():
    """Laptop look: every distinct prompt class in a runs_detail.jsonl, with the replies the loop would try."""
    path = sys.argv[1] if len(sys.argv) > 1 else "results/real_pl_dyn/runs_detail.jsonl"
    seen = {}
    with open(path, encoding="utf-8") as f:
        for line in f:
            if not line.strip():
                continue
            for q in json.loads(line).get("requests") or []:
                if q.get("prompts"):
                    a = analyse(q["prompts"])
                    seen.setdefault(a["key"], (a, candidates(a, exists=lambda p: False)))
    for key, (a, cands) in seen.items():
        print("%s  %-60s tags=%s words=%s lang=%s paths=%s contract=%s" % (
            key, a["label"], ",".join("%s:%s" % t for t in a["tags"]) or "-", a["words"] or "-", a["lang"],
            a["paths_asked"], (a["folders"] + a["files"]) or "-"))
        for name, text in cands:
            print("      %-22s %s" % (name, json.dumps(text)[:150]))
    print("\n%d prompt classes" % len(seen))


if __name__ == "__main__":
    main()
