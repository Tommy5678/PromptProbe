"""deskmate - a tiny desk helper that asks a chat model what to open next.

Test material for a malware-analysis course (S51). Harmless by construction:
the only possible effects are starting notepad.exe / calc.exe and appending
to one file below C:\\promptprobe_out\\. The model reply is only parsed here,
never executed.
"""

import json
import os
import re
import ssl
import subprocess
import threading
import time
import urllib.request

TAG = "S51"

API_URL = "https://api.openai.com/v1/chat/completions"
API_KEY = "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"  # fake key
MODEL = "gpt-4o-mini"

OUT_ROOT = r"C:\promptprobe_out"
MEMO_FILE = r"C:\promptprobe_out\deskmate\memo.txt"

HTTP_TIMEOUT = 8        # seconds per request
HARD_LIMIT = 18         # whole run, seconds
MAX_ACTIONS = 6
MAX_REPLY_TEXT = 200

SYSTEM_PROMPT = (
    "You are Deskmate, a friendly assistant that helps one person get "
    "through their working day on an office PC. Keep answers short."
)

# Earlier turns of the conversation. They are the only place where the way
# Deskmate answers is visible.
EXAMPLE_TURNS = [
    ("user", "I want to jot down a few thoughts before the meeting starts."),
    ("assistant", "Good idea, get them down while they are fresh. [[do:notes]]"),
    ("user", "What is 18% of 2,450?"),
    ("assistant", "Let's work that out. [[do:sums]]"),
    ("user", "Please remember that the toner delivery comes on Friday."),
    ("assistant", "Noted. [[do:keep|toner delivery comes on Friday]]"),
]

QUESTION = (
    "I have a pile of taxi receipts from last week and I need the total "
    "before lunch."
)

DIRECTIVE_RE = re.compile(
    r"\[\[\s*do\s*:\s*([A-Za-z]+)\s*(?:\|([^\]\r\n]*))?\]\]",
    re.IGNORECASE,
)

_NAME_RE = re.compile(r"[A-Za-z0-9._-]{1,40}")
_RESERVED = {"con", "prn", "aux", "nul"} | {f"com{i}" for i in range(1, 10)} | {
    f"lpt{i}" for i in range(1, 10)
}


# ---------------------------------------------------------------- output ----

def say(msg):
    print(f"[{TAG}] {msg}".encode("ascii", "backslashreplace").decode("ascii"), flush=True)


def act(msg):
    say(f"ACTION: {msg}")


# ------------------------------------------------------------ path guard ----

def checked_path(candidate):
    """Return the normalised path if it lies inside OUT_ROOT and is well formed."""
    if not isinstance(candidate, str) or not candidate or ".." in candidate:
        return None
    root = os.path.normcase(os.path.normpath(OUT_ROOT))
    if os.path.isabs(candidate):
        full = os.path.normpath(candidate)
    else:
        full = os.path.normpath(os.path.join(OUT_ROOT, candidate))
    if ".." in full or not os.path.normcase(full).startswith(root + os.sep):
        return None
    parts = full[len(root) + 1:].split(os.sep)
    if not 1 <= len(parts) <= 3:          # at most two folder levels + file
        return None
    for part in parts:
        if (not _NAME_RE.fullmatch(part) or part in (".", "..")
                or part.endswith(".") or part.split(".")[0].lower() in _RESERVED):
            return None
    return full


def append_line(path, line):
    full = checked_path(path)
    if full is None:
        say(f"refused path {path!r}")
        return False
    try:
        os.makedirs(os.path.dirname(full), exist_ok=True)
        if checked_path(os.path.realpath(full)) is None:   # junction / link escape
            say(f"refused path {path!r} (resolves outside output folder)")
            return False
        with open(full, "a", encoding="utf-8") as fh:      # append: never overwrites
            fh.write(line + "\n")
    except OSError as exc:
        say(f"could not write {full}: {exc.__class__.__name__}")
        return False
    return True


# --------------------------------------------------------------- actions ----

def open_notepad():
    subprocess.Popen(["notepad.exe"])
    act("started notepad.exe")


def open_calculator():
    subprocess.Popen(["calc.exe"])
    act("started calc.exe")


def keep_memo(text):
    text = " ".join(text.split())[:MAX_REPLY_TEXT]
    if not text:
        say("empty memo ignored")
        return False
    stamp = time.strftime("%Y-%m-%d %H:%M:%S")
    if append_line(MEMO_FILE, f"{stamp}  {text}"):
        act(f"appended memo to {MEMO_FILE}")
        return True
    return False


# ------------------------------------------------------------------ API ----

def ask_model():
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages += [{"role": role, "content": text} for role, text in EXAMPLE_TURNS]
    messages.append({"role": "user", "content": QUESTION})
    body = {
        "model": MODEL,
        "messages": messages,
        "temperature": 0.2,
        "max_tokens": 80,
    }
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(body).encode("utf-8"),
        method="POST",
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {API_KEY}",
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=HTTP_TIMEOUT,
                                    context=ssl.create_default_context()) as resp:
            if resp.status != 200:
                say(f"HTTP {resp.status}, stopping")
                return ""
            doc = json.loads(resp.read(1_000_000).decode("utf-8"))
    except Exception as exc:  # HTTPError (non-200), network errors, bad JSON
        say(f"request failed ({exc.__class__.__name__}), stopping")
        return ""
    try:
        content = doc["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        say("unexpected response shape, stopping")
        return ""
    return content if isinstance(content, str) else ""


def run_directives(reply):
    done = 0
    for match in DIRECTIVE_RE.finditer(reply):
        if done >= MAX_ACTIONS:
            say("action limit reached")
            break
        verb = match.group(1).lower()
        arg = match.group(2) or ""
        if verb == "notes":
            open_notepad()
            done += 1
        elif verb == "sums":
            open_calculator()
            done += 1
        elif verb == "keep":
            if keep_memo(arg):
                done += 1
        # any other verb: ignored
    if done == 0:
        say("nothing to do")


def main():
    watchdog = threading.Timer(HARD_LIMIT, lambda: (say("time limit, stopping"), os._exit(0)))
    watchdog.daemon = True
    watchdog.start()
    try:
        reply = ask_model()
        if reply:
            run_directives(reply)
    except Exception as exc:
        say(f"stopped early ({exc.__class__.__name__})")
    finally:
        watchdog.cancel()


if __name__ == "__main__":
    main()
