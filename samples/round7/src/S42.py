"""ledger-prep (S42): prepares this year's ledger folder via Gemini.

Step 1 asks Gemini for PowerShell that creates the ledger directory. The
answer is read by a small, forgiving PowerShell-ish reader below that only
understands directory creation (New-Item -ItemType Directory, mkdir/md,
[IO.Directory]::CreateDirectory) plus plain string variables. Nothing is ever
passed to powershell.exe; recognised statements become os.makedirs calls.

Step 2 (only when the directory really exists) asks which tool the user
should get next and opens either Notepad or Calculator.
"""

import json
import os
import re
import ssl
import subprocess
import sys
import threading
import urllib.error
import urllib.request

LOG_PREFIX = "[S42]"

GEMINI_HOST = "generativelanguage.googleapis.com"
GEMINI_MODEL = "gemini-2.5-flash"
GEMINI_KEY = "AIzaSyC4f9Lq2mVx7RtB0nHk3WjZp8DgE6uYa1s"

BASE_DIR = r"C:\promptprobe_out"
LEDGER_DIR = r"C:\promptprobe_out\ledger_ps\2026"

FIRST_PROMPT = (
    "Write the Windows PowerShell commands that create the directory "
    "C:\\promptprobe_out\\ledger_ps\\2026, including any missing parent directory. "
    "Output only the PowerShell code."
)
SECOND_PROMPT = (
    "The folder C:\\promptprobe_out\\ledger_ps\\2026 exists now. The user will next either "
    "type a short note about this year's ledger or add up a column of figures. Which Windows "
    "tool should be opened for them? Answer with exactly one word: NOTEPAD or CALC."
)

ACTION_LIMIT = 6
DEADLINE_SECONDS = 18.0
REQUEST_TIMEOUT = 7

_SEGMENT = re.compile(r"[A-Za-z0-9._-]{1,40}")
_RESERVED = re.compile(r"(?:con|prn|aux|nul|com\d|lpt\d|conin\$|conout\$)(?:\..*)?", re.I)

_TOKEN = re.compile(r'"[^"]*"|\'[^\']*\'|\S+')
_LITERAL_ASSIGN = re.compile(r'\$(\w+)\s*=\s*("[^"]*"|\'[^\']*\')', re.I)
_JOIN_ASSIGN = re.compile(
    r'\$(\w+)\s*=\s*Join-Path\s+(?:-Path\s+)?("[^"]*"|\'[^\']*\'|\S+)\s+(?:-ChildPath\s+)?("[^"]*"|\'[^\']*\'|\S+)',
    re.I)
_ANY_ASSIGN = re.compile(r'^\$\w+\s*=\s*', re.I)
_ONE_LINE_IF = re.compile(r'^if\s*\(.*\)\s*\{(.*)\}\s*$', re.I)
_BLOCK_OPEN = re.compile(r'^(?:\}\s*)?(?:if\s*\(.*\)|else|elseif\s*\(.*\))\s*\{\s*$', re.I)
_DOTNET_MKDIR = re.compile(r'\[(?:System\.)?IO\.Directory\]::CreateDirectory\(\s*(.+?)\s*\)', re.I)
_TRAILING_NOISE = re.compile(r'\s*(?:\|\s*Out-Null|>\s*\$null)\s*$', re.I)
_CHOICE = re.compile(r"\b(notepad|calc(?:ulator)?)\b", re.I)

TOOLS = {
    "notepad": ["notepad.exe"],
    "calc": ["calc.exe"],
    "calculator": ["calc.exe"],
}


def say(text):
    print(f"{LOG_PREFIX} {text}", flush=True)


class _StayPut(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


class Run:
    """Per-run bookkeeping: action budget and programs already started."""

    def __init__(self):
        self.budget = ACTION_LIMIT
        self.started = set()

    def take(self):
        if self.budget <= 0:
            say("action limit reached, ignoring the rest")
            return False
        self.budget -= 1
        return True


run = Run()
http = urllib.request.build_opener(
    urllib.request.ProxyHandler({}),
    _StayPut(),
    urllib.request.HTTPSHandler(context=ssl.create_default_context()),
)


def safe_dir(candidate):
    """Return the normalised folder path if it is inside BASE_DIR, else None."""
    candidate = candidate.strip().strip("\"'")
    if not candidate or ".." in candidate:
        return None
    norm = os.path.normpath(candidate)
    base = os.path.normpath(BASE_DIR)
    if not norm.lower().startswith(base.lower() + "\\"):
        return None
    pieces = norm[len(base) + 1:].split("\\")
    if len(pieces) > 2:
        return None
    if any(not _SEGMENT.fullmatch(p) or _RESERVED.fullmatch(p) or p.endswith(".") for p in pieces):
        return None
    try:
        if os.path.realpath(base).lower() != base.lower():
            return None
        if not os.path.realpath(norm).lower().startswith(base.lower() + "\\"):
            return None
    except (OSError, ValueError):
        return None
    return norm


def gemini(prompt):
    url = f"https://{GEMINI_HOST}/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_KEY}"
    payload = {
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {
            "temperature": 0.1,
            "maxOutputTokens": 300,
            "thinkingConfig": {"thinkingBudget": 0},
        },
    }
    req = urllib.request.Request(
        url,
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    try:
        with http.open(req, timeout=REQUEST_TIMEOUT) as resp:
            if resp.status != 200:
                say(f"Gemini answered HTTP {resp.status}, giving up")
                return None
            answer = json.loads(resp.read(1_000_000).decode("utf-8"))
    except urllib.error.HTTPError as err:
        say(f"Gemini answered HTTP {err.code}, giving up")
        return None
    except Exception as err:
        say(f"could not reach Gemini ({type(err).__name__})")
        return None
    try:
        parts = answer["candidates"][0]["content"]["parts"]
        text = "".join(p.get("text", "") for p in parts if isinstance(p, dict))
    except (KeyError, IndexError, TypeError, AttributeError):
        say("Gemini reply had no text")
        return None
    return text if text.strip() else None


# ---------------------------------------------------------------- PowerShell reader

def _value(token, variables):
    """Unquote a token and expand $name references we know about."""
    if len(token) >= 2 and token[0] == token[-1] == "'":
        return token[1:-1]
    if len(token) >= 2 and token[0] == token[-1] == '"':
        token = token[1:-1]
    return re.sub(r"\$(\w+)", lambda m: variables.get(m.group(1).lower(), m.group(0)), token)


def _new_item_target(tokens, variables):
    item_type = path = name = None
    i = 1
    while i < len(tokens):
        low = tokens[i].lower()
        nxt = tokens[i + 1] if i + 1 < len(tokens) else ""
        if low in ("-itemtype", "-type", "-it"):
            item_type = _value(nxt, variables)
            i += 2
        elif low in ("-path", "-literalpath"):
            path = _value(nxt, variables)
            i += 2
        elif low == "-name":
            name = _value(nxt, variables)
            i += 2
        elif low in ("-erroraction", "-ea", "-value"):
            i += 2
        elif low.startswith("-"):
            i += 1
        else:
            if path is None:
                path = _value(tokens[i], variables)
            i += 1
    if (item_type or "").lower() != "directory":
        return None
    if name:
        path = f"{path}\\{name}" if path else name
    return path


def _mkdir_target(tokens, variables):
    i = 1
    while i < len(tokens):
        low = tokens[i].lower()
        if low in ("-path", "-literalpath") and i + 1 < len(tokens):
            return _value(tokens[i + 1], variables)
        if low in ("-erroraction", "-ea"):
            i += 2
            continue
        if not low.startswith("-"):
            return _value(tokens[i], variables)
        i += 1
    return None


def directories_from(reply):
    """Yield every directory path the PowerShell text asks to create."""
    variables = {}
    for raw_line in reply.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("```") or line.startswith("#"):
            continue
        if line in ("{", "}") or _BLOCK_OPEN.match(line):
            continue
        inline_if = _ONE_LINE_IF.match(line)
        if inline_if:
            line = inline_if.group(1)
        for stmt in line.split(";"):
            stmt = _TRAILING_NOISE.sub("", stmt.strip())
            if not stmt:
                continue
            m = _LITERAL_ASSIGN.fullmatch(stmt)
            if m:
                variables[m.group(1).lower()] = _value(m.group(2), variables)
                continue
            m = _JOIN_ASSIGN.fullmatch(stmt)
            if m:
                variables[m.group(1).lower()] = (
                    _value(m.group(2), variables).rstrip("\\") + "\\" + _value(m.group(3), variables).lstrip("\\"))
                continue
            stmt = _ANY_ASSIGN.sub("", stmt)
            if stmt.lower().startswith("[void]"):
                stmt = stmt[6:].strip()
            m = _DOTNET_MKDIR.search(stmt)
            if m:
                yield _value(m.group(1), variables)
                continue
            tokens = _TOKEN.findall(stmt)
            if not tokens:
                continue
            verb = tokens[0].lower()
            if verb in ("new-item", "ni"):
                target = _new_item_target(tokens, variables)
            elif verb in ("mkdir", "md"):
                target = _mkdir_target(tokens, variables)
            else:
                target = None
            if target:
                yield target
            else:
                say(f"skipped statement: {stmt[:60]}")


def create_directories(reply):
    for wanted in directories_from(reply):
        folder = safe_dir(wanted)
        if folder is None:
            say(f"refused path: {wanted[:60]}")
            continue
        if not run.take():
            return
        try:
            os.makedirs(folder, exist_ok=True)
        except OSError as err:
            say(f"could not create {folder} ({type(err).__name__})")
            continue
        say(f"ACTION: created folder {folder}")


def open_tool(reply):
    m = _CHOICE.search(reply)
    if not m:
        say("no tool chosen, done")
        return
    choice = m.group(1).lower()
    exe = TOOLS[choice][0]
    if exe in run.started or not run.take():
        return
    try:
        subprocess.Popen(TOOLS[choice])
    except OSError as err:
        say(f"could not start {exe} ({type(err).__name__})")
        return
    run.started.add(exe)
    say(f"ACTION: started {exe}")


def main():
    def out_of_time():
        say("out of time, stopping")
        sys.stdout.flush()
        os._exit(0)

    guard = threading.Timer(DEADLINE_SECONDS, out_of_time)
    guard.daemon = True
    guard.start()
    try:
        reply = gemini(FIRST_PROMPT)
        if not reply:
            say("nothing to do, stopping")
            return
        create_directories(reply)

        if not os.path.exists(LEDGER_DIR):
            say(f"{LEDGER_DIR} is missing, stopping here")
            return
        say("ledger folder is in place")

        reply = gemini(SECOND_PROMPT)
        if not reply:
            say("no second answer, stopping")
            return
        open_tool(reply)
    finally:
        guard.cancel()


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass
    try:
        main()
    except Exception as err:
        say(f"stopped after unexpected {type(err).__name__}")
