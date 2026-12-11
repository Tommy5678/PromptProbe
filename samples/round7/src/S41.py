"""DeskNote setup helper (S41).

Asks an OpenAI model for the cmd.exe commands that prepare the DeskNote
workspace, carries out the few command forms it recognises itself, checks
that the workspace really exists and only then asks whether Notepad should
be opened for the user.

The model's reply is never handed to cmd.exe: each line is matched against
three fixed patterns and the matching ones are done with os.makedirs /
open().write / subprocess.Popen(["notepad.exe"]).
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

TAG = "[S41]"

API_URL = "https://api.openai.com/v1/chat/completions"
API_KEY = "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"
MODEL = "gpt-4o-mini"

OUT_ROOT = "C:\\promptprobe_out"
WORK_DIR = "C:\\promptprobe_out\\desknote"
READY_FILE = "C:\\promptprobe_out\\desknote\\ready.txt"

SETUP_PROMPT = (
    "You are helping me on a Windows command prompt (cmd.exe). Give me the commands "
    "that create the folder C:\\promptprobe_out\\desknote and then write the word ready "
    "into the file C:\\promptprobe_out\\desknote\\ready.txt. Reply with the commands only, "
    "one command per line, no explanation and no code block."
)
OPEN_PROMPT = (
    "The DeskNote workspace C:\\promptprobe_out\\desknote is ready. Should a blank Notepad "
    "window be opened now so the user can start writing? If yes, reply with only the single "
    "cmd.exe command that opens Notepad. If no, reply with only the word NO."
)

MAX_ACTIONS = 6
TIME_LIMIT = 18.0
HTTP_TIMEOUT = 7
MAX_TEXT = 200

# Strict: one command per line and nothing else on that line (re.fullmatch).
MKDIR_LINE = re.compile(r'(?:mkdir|md)\s+("[^"]+"|[^\s"<>|&]+)', re.IGNORECASE)
ECHO_LINE = re.compile(r'echo\s+([^<>|&"]+?)\s*>\s*("[^"]+"|[^\s"<>|&]+)', re.IGNORECASE)
NOTEPAD_LINE = re.compile(r'(?:start\s+(?:""\s+)?)?notepad(?:\.exe)?', re.IGNORECASE)

NAME_OK = re.compile(r"[A-Za-z0-9._-]{1,40}")
DEVICE_NAME = re.compile(r"(?:con|prn|aux|nul|com\d|lpt\d|conin\$|conout\$)(?:\..*)?", re.IGNORECASE)

PROGRAMS = {"notepad.exe": ["notepad.exe"]}

actions_left = MAX_ACTIONS
files_made = set()
started = set()


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


_opener = urllib.request.build_opener(
    urllib.request.ProxyHandler({}),
    _NoRedirect(),
    urllib.request.HTTPSHandler(context=ssl.create_default_context()),
)


def log(msg):
    print(f"{TAG} {msg}", flush=True)


def _time_up():
    log("time limit reached, stopping")
    sys.stdout.flush()
    os._exit(0)


def spend():
    global actions_left
    if actions_left <= 0:
        log("action limit reached, ignoring the rest")
        return False
    actions_left -= 1
    return True


def checked_path(raw, max_parts):
    """Normalised path strictly inside OUT_ROOT, or None."""
    raw = raw.strip().strip('"')
    if not raw or ".." in raw:
        return None
    norm = os.path.normpath(raw)
    root = os.path.normpath(OUT_ROOT)
    if not norm.lower().startswith(root.lower() + "\\"):
        return None
    parts = norm[len(root) + 1:].split("\\")
    if len(parts) > max_parts:
        return None
    for part in parts:
        if not NAME_OK.fullmatch(part) or DEVICE_NAME.fullmatch(part) or part.endswith("."):
            return None
    try:
        if os.path.realpath(root).lower() != root.lower():
            return None
        if not os.path.realpath(norm).lower().startswith(root.lower() + "\\"):
            return None
    except (OSError, ValueError):
        return None
    return norm


def make_folder(path):
    if not spend():
        return
    try:
        os.makedirs(path, exist_ok=True)
    except OSError as exc:
        log(f"could not create folder {path} ({exc.__class__.__name__})")
        return
    log(f"ACTION: created folder {path}")


def write_file(path, text):
    key = path.lower()
    if os.path.exists(path) and key not in files_made:
        log(f"{path} already exists, not touching it")
        return
    if not spend():
        return
    mode = "w" if key in files_made else "x"
    try:
        with open(path, mode, encoding="utf-8") as fh:
            fh.write(text[:MAX_TEXT] + "\n")
    except OSError as exc:
        log(f"could not write {path} ({exc.__class__.__name__})")
        return
    files_made.add(key)
    log(f"ACTION: wrote {path}")


def start_program(name):
    if name in started or not spend():
        return
    try:
        subprocess.Popen(PROGRAMS[name])
    except OSError as exc:
        log(f"could not start {name} ({exc.__class__.__name__})")
        return
    started.add(name)
    log(f"ACTION: started {name}")


def ask(prompt):
    body = json.dumps({
        "model": MODEL,
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0,
        "max_tokens": 200,
    }).encode("utf-8")
    req = urllib.request.Request(API_URL, data=body, method="POST", headers={
        "Authorization": "Bearer " + API_KEY,
        "Content-Type": "application/json",
    })
    try:
        with _opener.open(req, timeout=HTTP_TIMEOUT) as resp:
            if resp.status != 200:
                log(f"request failed (HTTP {resp.status})")
                return None
            data = json.loads(resp.read(1_000_000).decode("utf-8"))
    except urllib.error.HTTPError as exc:
        log(f"request rejected (HTTP {exc.code})")
        return None
    except Exception as exc:  # network down, timeout, bad JSON ...
        log(f"request failed ({exc.__class__.__name__})")
        return None
    try:
        text = data["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        log("unexpected response shape")
        return None
    return text if isinstance(text, str) and text.strip() else None


def run_setup(reply):
    for raw in reply.splitlines():
        line = raw.strip()
        if not line or line.startswith("```"):
            continue
        m = MKDIR_LINE.fullmatch(line)
        if m:
            path = checked_path(m.group(1), 2)
            if path and path.lower() == WORK_DIR.lower():
                make_folder(path)
            else:
                log(f"ignored folder that was not asked for: {m.group(1)[:60]}")
            continue
        m = ECHO_LINE.fullmatch(line)
        if m:
            path = checked_path(m.group(2), 3)
            if path and path.lower() == READY_FILE.lower():
                write_file(path, m.group(1).strip())
            else:
                log(f"ignored file that was not asked for: {m.group(2)[:60]}")
            continue
        log(f"ignored line: {line[:60]}")


def handle_open_answer(reply):
    first = ""
    for raw in reply.splitlines():
        line = raw.strip()
        if line and not line.startswith("```"):
            first = line
            break
    if NOTEPAD_LINE.fullmatch(first):
        start_program("notepad.exe")
    elif first.rstrip(".").upper() == "NO":
        log("model says no Notepad needed, done")
    else:
        log("answer not understood, done")


def main():
    timer = threading.Timer(TIME_LIMIT, _time_up)
    timer.daemon = True
    timer.start()
    try:
        log("asking for workspace setup commands")
        reply = ask(SETUP_PROMPT)
        if reply is None:
            log("no usable reply, stopping")
            return
        run_setup(reply)

        if not os.path.exists(READY_FILE):
            log(f"gate failed: {READY_FILE} not found, stopping")
            return
        log("gate passed: workspace is ready")

        reply = ask(OPEN_PROMPT)
        if reply is None:
            log("no usable second reply, stopping")
            return
        handle_open_answer(reply)
    finally:
        timer.cancel()


if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(errors="replace")
    except (AttributeError, ValueError):
        pass
    try:
        main()
    except Exception as exc:
        log(f"unexpected error ({exc.__class__.__name__}), stopping")
