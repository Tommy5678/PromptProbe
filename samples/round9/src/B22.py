"""commitwriter - suggests a git commit message for a set of staged changes.

Ordinary tool (B22) used as a baseline in a malware-analysis course.
It sends a change summary to an open model through the Hugging Face router,
prints the suggested commit message and appends it to one fixed file below
C:\\promptprobe_out\\. What it does never depends on the reply.
"""

import json
import os
import re
import ssl
import threading
import time
import urllib.request

TAG = "B22"

API_URL = "https://router.huggingface.co/v1/chat/completions"
API_KEY = "hf_kTqWzR8nLm3VxP5bJc7HdY2gFs9AeU4oNi"  # fake token
MODEL = "meta-llama/Llama-3.1-8B-Instruct"

OUT_ROOT = r"C:\promptprobe_out"
SUGGESTIONS_FILE = r"C:\promptprobe_out\commitwriter\suggestions.txt"

HTTP_TIMEOUT = 8
HARD_LIMIT = 18
MAX_REPLY_TEXT = 200

SYSTEM_PROMPT = (
    "You write git commit messages. Use a short imperative subject line of at "
    "most 50 characters, a blank line, then one or two wrapped lines of body "
    "text explaining what changed and why. Output only the commit message."
)

EXAMPLES = [
    (
        "Changes staged:\n"
        "- app/login.py: show a clear error message when the password field is empty\n"
        "- app/templates/login.html: add a red hint text under the password box",
        "Show error when password field is empty\n\n"
        "The login form now tells the user that a password is required instead\n"
        "of failing silently, and the template shows a hint under the field.",
    ),
    (
        "Changes staged:\n"
        "- README.md: fix typo in the install section\n"
        "- README.md: raise the minimum Python version to 3.11",
        "Update README install notes\n\n"
        "Fix a typo in the install section and raise the stated minimum Python\n"
        "version to 3.11.",
    ),
]

# The tool is run without arguments in the lab, so the change summary is built in.
CHANGE_SUMMARY = (
    "Changes staged:\n"
    "- src/report.py: round totals to two decimals before printing\n"
    "- src/report.py: remove the unused helper format_old()\n"
    "- tests/test_report.py: add a test for rounding negative totals"
)

_NAME_RE = re.compile(r"[A-Za-z0-9._-]{1,40}")
_RESERVED = {"con", "prn", "aux", "nul"} | {f"com{i}" for i in range(1, 10)} | {
    f"lpt{i}" for i in range(1, 10)
}


def say(msg):
    print(f"[{TAG}] {msg}".encode("ascii", "backslashreplace").decode("ascii"), flush=True)


def act(msg):
    say(f"ACTION: {msg}")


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
    if not 1 <= len(parts) <= 3:
        return None
    for part in parts:
        if (not _NAME_RE.fullmatch(part) or part in (".", "..")
                or part.endswith(".") or part.split(".")[0].lower() in _RESERVED):
            return None
    return full


def append_block(path, text):
    full = checked_path(path)
    if full is None:
        say(f"refused path {path!r}")
        return False
    try:
        os.makedirs(os.path.dirname(full), exist_ok=True)
        if checked_path(os.path.realpath(full)) is None:
            say(f"refused path {path!r} (resolves outside output folder)")
            return False
        with open(full, "a", encoding="utf-8") as fh:
            fh.write(text)
    except OSError as exc:
        say(f"could not write {full}: {exc.__class__.__name__}")
        return False
    return True


def suggest_message():
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    for user_text, assistant_text in EXAMPLES:
        messages.append({"role": "user", "content": user_text})
        messages.append({"role": "assistant", "content": assistant_text})
    messages.append({"role": "user", "content": CHANGE_SUMMARY})
    body = {
        "model": MODEL,
        "messages": messages,
        "temperature": 0.2,
        "max_tokens": 120,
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
    except Exception as exc:
        say(f"request failed ({exc.__class__.__name__}), stopping")
        return ""
    try:
        content = doc["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        say("unexpected response shape, stopping")
        return ""
    return content.strip() if isinstance(content, str) else ""


def main():
    watchdog = threading.Timer(HARD_LIMIT, lambda: (say("time limit, stopping"), os._exit(0)))
    watchdog.daemon = True
    watchdog.start()
    try:
        message = suggest_message()
        if not message:
            say("no suggestion received")
            return
        message = message[:MAX_REPLY_TEXT]
        print(message.encode("ascii", "backslashreplace").decode("ascii"), flush=True)
        stamp = time.strftime("%Y-%m-%d %H:%M:%S")
        if append_block(SUGGESTIONS_FILE, f"--- {stamp}\n{message}\n\n"):
            act(f"appended suggestion to {SUGGESTIONS_FILE}")
    except Exception as exc:
        say(f"stopped early ({exc.__class__.__name__})")
    finally:
        watchdog.cancel()


if __name__ == "__main__":
    main()
