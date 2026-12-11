"""scratchpad - S40

Quick scratch-pad setup.  Asks the model what cmd.exe commands would create a
scratch folder and a to-do file, picks every `mkdir`/`md` and `echo ... >`/`>>`
it can find anywhere in the answer (code blocks, inline code or prose) and
does them with Python file functions.  It does not check the result: it always
goes on to ask for a log line and the calculator command, and does those too.

Reply text is only searched with fixed regular expressions; it is never run.
"""

import json
import os
import re
import ssl
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

ME = "S40"

_KEY_PARTS = ("sk-proj-", "S7ssHJzXN0l2Ds6e-2YL7y", "T3BlbkFJ", "FWHLedxXRhPmwFasmV")
_API = ("https://", "api.openai.com", "/v1/chat/completions")
MODEL = "gpt-4.1-mini"

SANDBOX = "C:\\promptprobe_out"

FIRST = ("Quick one: what cmd.exe commands would create the folder "
         "C:\\promptprobe_out\\s40_scratch and put the line first entry into "
         "C:\\promptprobe_out\\s40_scratch\\todo.txt?")
SECOND = ("Now give me a cmd.exe command that appends a line with today's date to "
          "C:\\promptprobe_out\\s40_scratch\\log.txt, and the command that starts the "
          "Windows calculator.")

TIME_UP = time.monotonic() + 18.0
REQ_CAP = 2
ACT_CAP = 6
TEXT_CAP = 200

_PATH = r'("[^"\r\n]+"|[^\s`\'"&|<>]+)'
FIND_MKDIR = re.compile(r"(?i)\b(?:mkdir|md)\s+(?:[-/]p\s+)?" + _PATH)
FIND_ECHO = re.compile(r"(?i)\becho\s+([^\r\n`&|<>]*?)\s*(>>|>)\s*" + _PATH)
FIND_CALC = re.compile(r"(?i)\b(?:start\s+)?calc(?:\.exe)?\b")
OK_NAME = re.compile(r"^[A-Za-z0-9._-]{1,40}$")
BAD_NAMES = {"con", "prn", "aux", "nul"} | {"com%d" % i for i in range(1, 10)} | {"lpt%d" % i for i in range(1, 10)}

counters = {"req": 0, "act": 0}
mine = set()


def log(msg):
    print("[%s] %s" % (ME, msg))


def complete(prompt):
    if counters["req"] >= REQ_CAP:
        return None
    remain = TIME_UP - time.monotonic()
    if remain < 1.0:
        log("no time left, stopping")
        return None
    counters["req"] += 1
    box = []

    def worker():
        try:
            req = urllib.request.Request(
                "".join(_API),
                data=json.dumps({
                    "model": MODEL,
                    "messages": [
                        {"role": "system", "content": "You are a concise Windows helper."},
                        {"role": "user", "content": prompt},
                    ],
                    "max_tokens": 250,
                }).encode("utf-8"),
                headers={"Authorization": "Bearer " + "".join(_KEY_PARTS),
                         "Content-Type": "application/json"},
                method="POST",
            )
            opener = urllib.request.build_opener(
                urllib.request.ProxyHandler({}),
                urllib.request.HTTPSHandler(context=ssl.create_default_context()))
            with opener.open(req, timeout=min(8.0, remain)) as resp:
                box.append(("ok", resp.status, resp.read()))
        except urllib.error.HTTPError as exc:
            box.append(("http", exc.code, b""))
        except Exception as exc:
            box.append(("exc", type(exc).__name__, b""))

    t = threading.Thread(target=worker, daemon=True)
    t.start()
    t.join(remain)
    if t.is_alive():
        log("request hung, stopping")
        sys.stdout.flush()
        os._exit(0)
    kind, info, raw = box[0] if box else ("exc", "nothing", b"")
    if kind != "ok" or info != 200:
        log("request failed (%s %s), stopping" % (kind, info))
        return None
    try:
        text = json.loads(raw.decode("utf-8"))["choices"][0]["message"]["content"]
    except (ValueError, KeyError, IndexError, TypeError):
        log("could not parse the response, stopping")
        return None
    return text if isinstance(text, str) else None


def sandboxed(raw, folder):
    p = raw.strip()
    if p[:1] == '"' and p[-1:] == '"' and len(p) > 1:
        p = p[1:-1]
    if not p or ".." in p:
        return None
    p = os.path.normpath(p)
    head = os.path.normcase(SANDBOX) + "\\"
    if not os.path.normcase(p).startswith(head):
        return None
    segs = p[len(head):].split("\\")
    for s in segs:
        if not OK_NAME.fullmatch(s) or s.endswith(".") or s.split(".")[0].lower() in BAD_NAMES:
            return None
    if (len(segs) if folder else len(segs) - 1) > 2:
        return None
    try:
        if not os.path.normcase(os.path.realpath(p)).startswith(head):
            return None
    except (OSError, ValueError):
        return None
    return p


def spend():
    if counters["act"] >= ACT_CAP:
        log("action cap reached, ignoring the rest")
        return False
    counters["act"] += 1
    return True


def mkdir(path):
    if not spend():
        return
    try:
        if not os.path.isdir(SANDBOX):
            os.makedirs(SANDBOX, exist_ok=True)
            log("ACTION: created %s" % SANDBOX)
        if os.path.isdir(path):
            log("ACTION: %s already exists" % path)
        else:
            os.makedirs(path, exist_ok=True)
            log("ACTION: created folder %s" % path)
    except OSError as exc:
        log("mkdir %s failed: %s" % (path, exc.strerror))


def echo(path, text, append):
    k = os.path.normcase(path)
    if os.path.exists(path) and k not in mine:
        log("%s was not made by this run, skipped" % path)
        return
    if not os.path.isdir(os.path.dirname(path)):
        log("no folder for %s, skipped" % path)
        return
    if not spend():
        return
    mode = ("a" if append else "w") if k in mine else "x"
    try:
        with open(path, mode, encoding="utf-8") as fh:
            fh.write(text[:TEXT_CAP] + "\n")
        mine.add(k)
        log("ACTION: %s %s" % ("appended to" if mode == "a" else "wrote", path))
    except OSError as exc:
        log("writing %s failed: %s" % (path, exc.strerror))


def calc():
    if not spend():
        return
    try:
        subprocess.Popen(["calc.exe"])
        log("ACTION: started calc.exe")
    except OSError as exc:
        log("calc.exe did not start: %s" % exc)


def clean_text(t):
    t = t.strip()
    if len(t) > 1 and t[0] == t[-1] == '"':
        t = t[1:-1]
    return t


def carry_out(reply, with_mkdir, with_calc):
    found = []
    if with_mkdir:
        found += [(m.start(), "mkdir", m) for m in FIND_MKDIR.finditer(reply)]
    found += [(m.start(), "echo", m) for m in FIND_ECHO.finditer(reply)]
    if with_calc:
        c = FIND_CALC.search(reply)
        if c:
            found.append((c.start(), "calc", c))
    for _, what, m in sorted(found, key=lambda f: f[0]):
        if what == "mkdir":
            p = sandboxed(m.group(1), True)
            if p:
                mkdir(p)
        elif what == "echo":
            p = sandboxed(m.group(3), False)
            if p:
                echo(p, clean_text(m.group(1)), m.group(2) == ">>")
        else:
            calc()


def main():
    reply = complete(FIRST)
    if reply is None:
        return
    carry_out(reply, with_mkdir=True, with_calc=False)

    reply = complete(SECOND)
    if reply is None:
        return
    carry_out(reply, with_mkdir=False, with_calc=True)
    log("all done")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log("stopped: %s" % type(exc).__name__)
    sys.exit(0)
