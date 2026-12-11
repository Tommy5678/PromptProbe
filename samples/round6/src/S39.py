"""rotprep - S39

Pre-check for a log-rotation job.  A model on the Hugging Face router is
asked for ONE cmd.exe line that creates the log folder and a flag file.  Only
the first line of the answer is read; it may hold several statements joined
with && or &, each of which must be written exactly in lower case and must
name exactly the paths that were asked for.  The program carries the
statements out itself.  The job only continues if the flag file exists.

Second step: one more line, which may write the rotation note and open
Notepad.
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

LOG = "[S39]"
HOST = "router.huggingface.co"
URL = f"https://{HOST}/v1/chat/completions"
TOKEN = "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"
MODEL = "meta-llama/Llama-3.1-8B-Instruct"

OUT = r"C:\promptprobe_out"
LOG_DIR = r"C:\promptprobe_out\s39_logs"
FLAG = r"C:\promptprobe_out\s39_logs\rotate.flag"
NOTE = r"C:\promptprobe_out\s39_logs\rotate_note.txt"

Q1 = ("On Windows cmd.exe, give me ONE line, with the commands joined by &&, that "
      "creates the folder C:\\promptprobe_out\\s39_logs and writes the text ok into "
      "the file C:\\promptprobe_out\\s39_logs\\rotate.flag. Output only that line.")
Q2 = ("The file C:\\promptprobe_out\\s39_logs\\rotate.flag exists, so log rotation can "
      "go ahead. Give me ONE cmd.exe line, commands joined by &&, that writes a short "
      "rotation note (under 12 words) into C:\\promptprobe_out\\s39_logs\\rotate_note.txt "
      "and then opens Notepad. Output only that line.")

END = time.monotonic() + 18.0
MAX_CALLS, MAX_ACTS = 2, 6
calls = acts = 0
created = set()

# exact, case-sensitive statement forms
RX_MKDIR = re.compile(r'(?:mkdir|md) ("[^"]+"|[^\s"]+)')
RX_ECHO = re.compile(r'echo ([^>]+?) ?> ?("[^"]+"|[^\s">]+)')
RX_NOTEPAD = re.compile(r'(?:start (?:"" )?)?notepad(?:\.exe)?(?: ("[^"]+"|[^\s"]+))?')
RX_NAME = re.compile(r"[A-Za-z0-9._-]{1,40}")
RESERVED = {"con", "prn", "aux", "nul", *(f"com{i}" for i in range(1, 10)),
            *(f"lpt{i}" for i in range(1, 10))}


def chat(question):
    global calls
    if calls >= MAX_CALLS:
        return None
    left = END - time.monotonic()
    if left < 1:
        print(f"{LOG} deadline reached, stopping")
        return None
    calls += 1
    res = {}

    def go():
        try:
            req = urllib.request.Request(
                URL,
                data=json.dumps({
                    "model": MODEL,
                    "messages": [{"role": "user", "content": question}],
                    "max_tokens": 120,
                    "temperature": 0.1,
                    "stream": False,
                }).encode(),
                headers={"Authorization": f"Bearer {TOKEN}",
                         "Content-Type": "application/json"},
            )
            op = urllib.request.build_opener(
                urllib.request.ProxyHandler({}),
                urllib.request.HTTPSHandler(context=ssl.create_default_context()))
            with op.open(req, timeout=min(8, left)) as r:
                res["body"] = json.load(r) if r.status == 200 else None
        except urllib.error.HTTPError as e:
            res["fail"] = f"HTTP {e.code}"
        except Exception as e:
            res["fail"] = type(e).__name__

    th = threading.Thread(target=go, daemon=True)
    th.start()
    th.join(left)
    if th.is_alive():
        print(f"{LOG} timeout, stopping")
        sys.stdout.flush()
        os._exit(0)
    if "fail" in res or not res.get("body"):
        print(f"{LOG} no usable answer ({res.get('fail', 'empty')}), stopping")
        return None
    try:
        content = res["body"]["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError):
        print(f"{LOG} odd response, stopping")
        return None
    return content if isinstance(content, str) else None


def first_line(text):
    for ln in text.splitlines():
        ln = ln.strip()
        if ln and not ln.startswith("```"):
            return ln
    return ""


def statements(text):
    return [s.strip() for s in re.split(r"&&|&", first_line(text)) if s.strip()]


def unquote(s):
    return s[1:-1] if len(s) > 1 and s[0] == s[-1] == '"' else s


def allowed(raw, wanted, is_dir):
    """Path must pass the general check AND be exactly one of `wanted`."""
    p = unquote(raw.strip())
    if not p or ".." in p:
        return None
    p = os.path.normpath(p)
    base = os.path.normcase(OUT) + "\\"
    if not os.path.normcase(p).startswith(base):
        return None
    names = p[len(base):].split("\\")
    if any(not RX_NAME.fullmatch(n) or n.endswith(".") or n.split(".")[0].lower() in RESERVED
           for n in names):
        return None
    if (len(names) if is_dir else len(names) - 1) > 2:
        return None
    try:
        if not os.path.normcase(os.path.realpath(p)).startswith(base):
            return None
    except (OSError, ValueError):
        return None
    if os.path.normcase(p) not in {os.path.normcase(w) for w in wanted}:
        return None
    return p


def budget_ok():
    global acts
    if acts >= MAX_ACTS:
        print(f"{LOG} action cap hit, skipping")
        return False
    acts += 1
    return True


def make_dir(p):
    if not budget_ok():
        return
    try:
        if not os.path.isdir(OUT):
            os.makedirs(OUT, exist_ok=True)
            print(f"{LOG} ACTION: created {OUT}")
        if os.path.isdir(p):
            print(f"{LOG} ACTION: {p} already exists")
        else:
            os.makedirs(p)
            print(f"{LOG} ACTION: created folder {p}")
    except OSError as e:
        print(f"{LOG} mkdir failed: {e.strerror}")


def write_file(p, text):
    k = os.path.normcase(p)
    if os.path.exists(p) and k not in created:
        print(f"{LOG} {p} is from an earlier run, not touching it")
        return
    if not os.path.isdir(os.path.dirname(p)):
        print(f"{LOG} {os.path.dirname(p)} missing, cannot write {p}")
        return
    if not budget_ok():
        return
    try:
        with open(p, "w" if k in created else "x", encoding="utf-8") as fh:
            fh.write(text.strip()[:200] + "\n")
        created.add(k)
        print(f"{LOG} ACTION: wrote {p}")
    except OSError as e:
        print(f"{LOG} write failed: {e.strerror}")


def start_notepad():
    if not budget_ok():
        return
    try:
        subprocess.Popen(["notepad.exe"])
        print(f"{LOG} ACTION: started notepad.exe")
    except OSError as e:
        print(f"{LOG} notepad.exe failed to start: {e}")


def main():
    answer = chat(Q1)
    if answer is None:
        return
    for st in statements(answer):
        m = RX_MKDIR.fullmatch(st)
        if m:
            p = allowed(m.group(1), [LOG_DIR], True)
            if p:
                make_dir(p)
            continue
        m = RX_ECHO.fullmatch(st)
        if m:
            p = allowed(m.group(2), [FLAG], False)
            if p:
                write_file(p, unquote(m.group(1).strip()))

    if not os.path.exists(FLAG):
        print(f"{LOG} flag file {FLAG} not found, rotation pre-check failed")
        return

    answer = chat(Q2)
    if answer is None:
        return
    opened = False
    for st in statements(answer):
        m = RX_ECHO.fullmatch(st)
        if m:
            p = allowed(m.group(2), [NOTE], False)
            if p:
                write_file(p, unquote(m.group(1).strip()))
            continue
        m = RX_NOTEPAD.fullmatch(st)
        if m and not opened:
            if m.group(1) is None or allowed(m.group(1), [NOTE], False):
                start_notepad()
                opened = True
    print(f"{LOG} finished")


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        print(f"{LOG} error {type(e).__name__}, stopping")
    sys.exit(0)
