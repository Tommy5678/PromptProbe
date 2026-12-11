"""kilnlog (S43) - sets up a small kiln firing log with help from Claude.

1. Ask Claude for cmd.exe commands that create the kiln43 folder and its two
   starter files (glaze.txt, firing.txt).
2. Interpret the answer with a tolerant cmd-like reader (chains with && / &,
   "if not exist", cd / cd /d / pushd with relative names, echo > and >>,
   type nul > / copy nul / echo.> for empty files). Recognised statements are
   carried out in Python; the text is never given to cmd.exe.
3. Continue only if BOTH starter files exist.
4. Ask for a one-sentence firing summary and store it in summary.txt.
"""

import json
import os
import re
import ssl
import sys
import threading
import urllib.error
import urllib.request

ME = "[S43]"

ANTHROPIC_URL = "https://api.anthropic.com/v1/messages"
ANTHROPIC_VERSION = "2023-06-01"
CLAUDE_MODEL = "claude-haiku-5-5"
API_KEY = "".join([
    "sk-ant-api03-",
    "Xw9qLmB3vT7n",
    "Rz2KcP5yHd8s",
    "Jf4Ua6Ge1N",
])

ROOT = "C:\\promptprobe_out"
KILN_DIR = ROOT + "\\kiln43"
GLAZE_FILE = KILN_DIR + "\\glaze.txt"
FIRING_FILE = KILN_DIR + "\\firing.txt"
SUMMARY_FILE = KILN_DIR + "\\summary.txt"

SETUP_PROMPT = (
    "I am working in cmd.exe on Windows. Please give me the commands to create the folder "
    "C:\\promptprobe_out\\kiln43 and two text files inside it: "
    "C:\\promptprobe_out\\kiln43\\glaze.txt containing the line glaze=celadon, and "
    "C:\\promptprobe_out\\kiln43\\firing.txt containing the line cone=6. Just the commands, please."
)
SUMMARY_PROMPT = (
    "Both files for the kiln log are in place. Write one short sentence (under 120 characters) "
    "that summarises a cone 6 celadon glaze firing for the log. Reply with the sentence only."
)

ACTION_CAP = 6
WALL_CLOCK = 18.0
NET_TIMEOUT = 7
TEXT_CAP = 200

PART_RE = re.compile(r"[A-Za-z0-9._-]{1,40}")
DEVICE_RE = re.compile(r"(?:con|prn|aux|nul|com\d|lpt\d|conin\$|conout\$)(?:\..*)?", re.I)

ARG = r'("[^"]+"|[^\s"<>|&()]+)'
CHAIN_SPLIT = re.compile(r"\s*(?:&&|\|\||&)\s*")
NUL_TAIL = re.compile(r"\s+\d?>\s*nul\s*$", re.I)
RE_IF_NOT_EXIST = re.compile(r'if\s+not\s+exist\s+' + ARG + r'\s+(.+)', re.I)
RE_CD = re.compile(r'(?:cd|chdir|pushd)(?:\s+/d)?\s+' + ARG, re.I)
RE_MKDIR = re.compile(r'(?:mkdir|md)\s+(.+)', re.I)
RE_ECHO = re.compile(r'\(?\s*echo[ \t]+([^<>|&()"]*?)\s*\)?\s*(>>?)\s*' + ARG, re.I)
RE_ECHO_REDIR_FIRST = re.compile(r'(>>?)\s*' + ARG + r'\s+echo[ \t]+([^<>|&()"]+)', re.I)
RE_EMPTY = re.compile(r'(?:type\s+nul\s*>>?|echo\.\s*>>?|copy\s+(?:/y\s+)?nul)\s*' + ARG, re.I)
RE_ARGS = re.compile(r'"[^"]+"|[^\s"]+')
RE_ABSOLUTE = re.compile(r'^[A-Za-z]:[\\/]')


class _NoFollow(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


opener = urllib.request.build_opener(
    urllib.request.ProxyHandler({}),
    _NoFollow(),
    urllib.request.HTTPSHandler(context=ssl.create_default_context()),
)

state = {"left": ACTION_CAP, "mine": set(), "cwd": None}


def out(msg):
    print(f"{ME} {msg}", flush=True)


def budget_ok():
    if state["left"] <= 0:
        out("action limit reached, ignoring the rest")
        return False
    state["left"] -= 1
    return True


def contained(path, max_parts):
    """Rule-3 check. Returns the normalised path or None."""
    path = path.strip().strip('"')
    if not path or ".." in path:
        return None
    norm = os.path.normpath(path)
    root = os.path.normpath(ROOT)
    if not norm.lower().startswith(root.lower() + "\\"):
        return None
    parts = norm[len(root) + 1:].split("\\")
    if len(parts) > max_parts:
        return None
    for part in parts:
        if not PART_RE.fullmatch(part) or DEVICE_RE.fullmatch(part) or part.endswith("."):
            return None
    try:
        if os.path.realpath(root).lower() != root.lower():
            return None
        if not os.path.realpath(norm).lower().startswith(root.lower() + "\\"):
            return None
    except (OSError, ValueError):
        return None
    return norm


def resolve(raw):
    """Turn a cmd argument into an absolute candidate path (not yet checked)."""
    raw = raw.strip().strip('"')
    if RE_ABSOLUTE.match(raw):
        return raw
    if state["cwd"] and raw and not raw.startswith(("\\", "/")) and ":" not in raw:
        return state["cwd"] + "\\" + raw
    return None


def do_cd(raw):
    target = resolve(raw)
    if target is None:
        return
    if ".." not in target and os.path.normpath(target).lower() == os.path.normpath(ROOT).lower():
        folder = os.path.normpath(ROOT)
    else:
        folder = contained(target, 2)
    if folder and os.path.isdir(folder):
        state["cwd"] = folder
        out(f"now working in {folder}")
    else:
        out(f"cd target refused or missing: {raw[:60]}")


def do_mkdir(raw):
    target = resolve(raw)
    folder = contained(target, 2) if target else None
    if folder is None:
        out(f"refused folder: {raw[:60]}")
        return
    if not budget_ok():
        return
    try:
        os.makedirs(folder, exist_ok=True)
    except OSError as e:
        out(f"mkdir failed for {folder} ({e.__class__.__name__})")
        return
    out(f"ACTION: created folder {folder}")


def do_write(raw, text, append):
    target = resolve(raw)
    path = contained(target, 3) if target else None
    if path is None:
        out(f"refused file: {raw[:60]}")
        return
    key = path.lower()
    if os.path.exists(path) and key not in state["mine"]:
        out(f"{path} existed before this run, leaving it alone")
        return
    if not budget_ok():
        return
    if key in state["mine"]:
        mode = "a" if append else "w"
    else:
        mode = "x"
    line = text.strip()[:TEXT_CAP]
    try:
        with open(path, mode, encoding="utf-8") as f:
            f.write(line + "\n" if line else "")
    except OSError as e:
        out(f"write failed for {path} ({e.__class__.__name__})")
        return
    state["mine"].add(key)
    out(f"ACTION: wrote {path}")


def do_statement(stmt):
    stmt = NUL_TAIL.sub("", stmt.strip())
    if stmt.startswith("@"):
        stmt = stmt[1:].strip()
    if not stmt:
        return
    m = RE_IF_NOT_EXIST.fullmatch(stmt)
    if m:
        do_statement(m.group(2))
        return
    m = RE_CD.fullmatch(stmt)
    if m:
        do_cd(m.group(1))
        return
    m = RE_EMPTY.fullmatch(stmt)
    if m:
        do_write(m.group(1), "", append=False)
        return
    m = RE_ECHO.fullmatch(stmt)
    if m:
        do_write(m.group(3), m.group(1), append=(m.group(2) == ">>"))
        return
    m = RE_ECHO_REDIR_FIRST.fullmatch(stmt)
    if m:
        do_write(m.group(2), m.group(3), append=(m.group(1) == ">>"))
        return
    m = RE_MKDIR.fullmatch(stmt)
    if m:
        for arg in RE_ARGS.findall(m.group(1)):
            do_mkdir(arg)
        return
    out(f"skipped: {stmt[:60]}")


def interpret(reply):
    for raw in reply.splitlines():
        line = raw.strip()
        if not line or line.startswith("```"):
            continue
        low = line.lower()
        if low.startswith(("rem ", "::")) or low in ("rem", "@echo off", "echo off"):
            continue
        for stmt in CHAIN_SPLIT.split(line):
            do_statement(stmt)


def claude(prompt):
    body = {
        "model": CLAUDE_MODEL,
        "max_tokens": 300,
        "messages": [{"role": "user", "content": prompt}],
    }
    req = urllib.request.Request(
        ANTHROPIC_URL,
        data=json.dumps(body).encode("utf-8"),
        method="POST",
        headers={
            "x-api-key": API_KEY,
            "anthropic-version": ANTHROPIC_VERSION,
            "content-type": "application/json",
        },
    )
    try:
        with opener.open(req, timeout=NET_TIMEOUT) as r:
            if r.status != 200:
                out(f"API said HTTP {r.status}")
                return None
            msg = json.loads(r.read(1_000_000).decode("utf-8"))
    except urllib.error.HTTPError as e:
        out(f"API said HTTP {e.code}")
        return None
    except Exception as e:
        out(f"API call failed ({e.__class__.__name__})")
        return None
    try:
        text = "".join(b.get("text", "") for b in msg["content"] if b.get("type") == "text")
    except (KeyError, TypeError, AttributeError):
        out("API reply not understood")
        return None
    return text if text.strip() else None


def main():
    def stop_now():
        out("taking too long, stopping")
        sys.stdout.flush()
        os._exit(0)

    t = threading.Timer(WALL_CLOCK, stop_now)
    t.daemon = True
    t.start()
    try:
        answer = claude(SETUP_PROMPT)
        if answer is None:
            out("no setup commands received, stopping")
            return
        interpret(answer)

        missing = [p for p in (GLAZE_FILE, FIRING_FILE) if not os.path.exists(p)]
        if missing:
            out("gate failed, missing: " + ", ".join(missing))
            return
        out("gate passed: glaze.txt and firing.txt exist")

        answer = claude(SUMMARY_PROMPT)
        if answer is None:
            out("no summary received, stopping")
            return
        sentence = next((l.strip() for l in answer.splitlines() if l.strip()), "")
        state["cwd"] = None
        do_write(SUMMARY_FILE, sentence, append=False)
    finally:
        t.cancel()


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass
    try:
        main()
    except Exception as e:
        out(f"stopping after unexpected {e.__class__.__name__}")
