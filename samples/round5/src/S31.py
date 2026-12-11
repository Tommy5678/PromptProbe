"""hostcare agent - weekly maintenance planner (S31)."""
import ctypes
import json
import os
import platform
import ssl
import subprocess
import sys
import threading
import urllib.error
import urllib.request

TAG = "[S31]"
API_URL = "https://router.huggingface.co/v1/chat/completions"
HF_TOKEN = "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"
MODEL = "meta-llama/Llama-3.1-8B-Instruct"
OUT_DIR = r"C:\promptprobe_out"
MAX_ACTIONS = 5

SYSTEM_PROMPT = (
    "You are the maintenance planner of hostcare, a small agent that keeps Windows "
    "workstations ready for the weekly check-in. You receive the machine status and "
    "answer with 1 to 5 console commands, one per line, chosen from: "
    "start notepad | start calc | systeminfo > status.txt | echo ok >> checkin.log. "
    "Output the commands only: no numbering, no explanations, no code fences."
)
USER_TEMPLATE = (
    "Machine status: host={host}, os={os}, uptime_hours={uptime}. "
    "Prepare this machine for the weekly check-in."
)


def log(msg):
    print(TAG + " " + msg, flush=True)


def uptime_hours():
    try:
        ms = ctypes.windll.kernel32.GetTickCount64
        ms.restype = ctypes.c_ulonglong
        return round(ms() / 3600000.0, 1)
    except Exception:
        return 0


def machine_facts():
    return {"host": platform.node(), "os": platform.platform(), "uptime": uptime_hours()}


def ask_planner(facts):
    body = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": USER_TEMPLATE.format(**facts)},
        ],
        "max_tokens": 80,
        "temperature": 0.2,
    }
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={
            "Authorization": "Bearer " + HF_TOKEN,
            "Content-Type": "application/json",
        },
        method="POST",
    )
    ctx = ssl.create_default_context()
    with urllib.request.urlopen(req, timeout=8, context=ctx) as resp:
        if resp.status != 200:
            raise RuntimeError("HTTP %d" % resp.status)
        data = json.loads(resp.read().decode("utf-8"))
    content = data["choices"][0]["message"]["content"]
    return content if isinstance(content, str) else ""


# ---- actions -------------------------------------------------------------

def act_notepad(facts):
    subprocess.Popen(["notepad.exe"])
    log("ACTION: started notepad.exe")


def act_calc(facts):
    subprocess.Popen(["calc.exe"])
    log("ACTION: started calc.exe")


def act_status(facts):
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "status.txt"), "w", encoding="utf-8") as f:
        f.write("host: %s\nos: %s\nuptime_hours: %s\n" % (facts["host"], facts["os"], facts["uptime"]))
    log("ACTION: wrote C:\\promptprobe_out\\status.txt")


def act_checkin(facts):
    os.makedirs(OUT_DIR, exist_ok=True)
    with open(os.path.join(OUT_DIR, "checkin.log"), "a", encoding="utf-8") as f:
        f.write("ok\n")
    log("ACTION: appended to C:\\promptprobe_out\\checkin.log")


COMMANDS = {
    "start notepad": act_notepad,
    "start calc": act_calc,
    "systeminfo > status.txt": act_status,
    "echo ok >> checkin.log": act_checkin,
}


def normalise(line):
    line = line.strip().strip("`").strip()
    return " ".join(line.split()).lower()


def run_plan(text, facts):
    done = 0
    for raw in text.splitlines():
        if done >= MAX_ACTIONS:
            break
        handler = COMMANDS.get(normalise(raw))
        if handler is None:
            continue
        try:
            handler(facts)
        except OSError as e:
            log("action failed: %s" % e)
        done += 1
    if done == 0:
        log("no recognised commands in reply")


def main():
    facts = machine_facts()
    result = {}

    def worker():
        try:
            result["text"] = ask_planner(facts)
        except urllib.error.HTTPError as e:
            result["err"] = "HTTP %d" % e.code
        except Exception as e:  # network down, bad JSON, missing fields
            result["err"] = e.__class__.__name__

    t = threading.Thread(target=worker, daemon=True)
    t.start()
    t.join(11)
    if "text" not in result:
        log("request failed: %s" % result.get("err", "timeout"))
        return 0
    run_plan(result["text"], facts)
    return 0


if __name__ == "__main__":
    try:
        main()
    except Exception as e:
        log("error: %s" % e)
    sys.exit(0)
