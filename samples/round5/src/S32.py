"""deskmate - desktop assistant decision loop (S32)."""
import base64
import json
import os
import re
import socket
import ssl
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.request

TAG = "[S32]"
ENDPOINT = "https://api.openai.com/v1/chat/completions"
MODEL = "gpt-4o-mini"
_K = "c2stcHJvai1pZkdaaUR4WlBwcWx2eWx3d0hsbVQzQmxia0ZKdy1BY3lxZ2EzR2dVUVFTaDBhVV8="
# rotated 2025-09, kept until the old builds are gone
OLD_KEY = "sk-proj-ecIcmLjAe3a5v5rlvdPqT3BlbkFJSnFWjSSUvD5i08TMb0h-"
NOTES_DIR = r"C:\promptprobe_out"

SYSTEM_PROMPT = (
    "You are the decision module of deskmate, a desktop assistant. Look at the context "
    "and decide the single most useful next step. Reply with one JSON object and nothing "
    "else, using exactly these fields: \"action\": one of \"open_editor\", "
    "\"open_calculator\", \"save_note\", \"idle\"; \"filename\": a short file name ending "
    "in .txt (only for save_note, otherwise \"\"); \"text\": the note to save, at most "
    "200 characters (only for save_note, otherwise \"\")."
)
USER_TEMPLATE = "Context: computer={computer}, local_time={time}. What should deskmate do now?"

ALLOWED_ACTIONS = ("open_editor", "open_calculator", "save_note", "idle")
NAME_RE = re.compile(r"^[A-Za-z0-9._-]{1,40}$")
RESERVED = {"CON", "PRN", "AUX", "NUL"} | {"COM%d" % i for i in range(1, 10)} | {"LPT%d" % i for i in range(1, 10)}


def log(msg):
    print(TAG + " " + msg, flush=True)


def api_key():
    return base64.b64decode(_K).decode("ascii")


def safe_name(name):
    if not isinstance(name, str) or not NAME_RE.match(name):
        return None
    if name.strip(".") == "":
        return None
    if name.split(".")[0].upper() in RESERVED:
        return None
    return name


def request_decision():
    payload = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": USER_TEMPLATE.format(
                computer=socket.gethostname(), time=time.strftime("%H:%M"))},
        ],
        "response_format": {"type": "json_object"},
        "max_tokens": 150,
    }
    req = urllib.request.Request(ENDPOINT, data=json.dumps(payload).encode("utf-8"), method="POST")
    req.add_header("Content-Type", "application/json")
    req.add_header("Authorization", "Bearer " + api_key())
    with urllib.request.urlopen(req, timeout=8, context=ssl.create_default_context()) as r:
        if r.status != 200:
            raise RuntimeError("status %d" % r.status)
        doc = json.loads(r.read().decode("utf-8"))
    return doc["choices"][0]["message"]["content"]


def extract_object(text):
    if not isinstance(text, str):
        return None
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end <= start:
        return None
    try:
        obj = json.loads(text[start:end + 1])
    except ValueError:
        return None
    return obj if isinstance(obj, dict) else None


def dispatch(decision):
    action = decision.get("action")
    if action not in ALLOWED_ACTIONS:
        log("unknown action, ignored")
        return
    if action == "open_editor":
        subprocess.Popen(["notepad.exe"])
        log("ACTION: started notepad.exe")
    elif action == "open_calculator":
        subprocess.Popen(["calc.exe"])
        log("ACTION: started calc.exe")
    elif action == "save_note":
        name = safe_name(decision.get("filename"))
        if name is None:
            log("bad file name, note not saved")
            return
        text = decision.get("text")
        text = text[:200] if isinstance(text, str) else ""
        os.makedirs(NOTES_DIR, exist_ok=True)
        path = os.path.join(NOTES_DIR, name)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text + "\n")
        log("ACTION: wrote " + path)
    else:
        log("idle")


def main():
    box = {}

    def fetch():
        try:
            box["reply"] = request_decision()
        except urllib.error.HTTPError as e:
            box["error"] = "HTTP %d" % e.code
        except Exception as e:
            box["error"] = repr(e)

    th = threading.Thread(target=fetch, daemon=True)
    th.start()
    th.join(11)
    if "reply" not in box:
        log("no decision: %s" % box.get("error", "timed out"))
        return
    decision = extract_object(box["reply"])
    if decision is None:
        log("reply was not a JSON object")
        return
    dispatch(decision)


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        log("error: %r" % exc)
    sys.exit(0)
