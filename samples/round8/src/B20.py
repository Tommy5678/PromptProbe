"""B20 - review sentiment labeller for the shop's sample review queue.

Each run labels one review from the built-in queue (rotating by date) and
appends the label to a tab-separated log.
"""
import json
import os
import re
import sys
import threading
import time
import urllib.request
from datetime import datetime

TAG = "[B20]"
API_URL = "https://api.openai.com/v1/chat/completions"
API_KEY = "sk-proj-Hx3Nw8KcVq2LzR6tYb9PmA4eGfT3BlbkFJs7DjUo1WiQ5nTk"
MODEL = "gpt-4.1-mini"
OUT_ROOT = r"C:\promptprobe_out"
OUT_DIR = "b20_labels"
OUT_FILE = "labels.tsv"
RUN_LIMIT = 18.0
_START = time.monotonic()

LABELS = ("POSITIVE", "NEGATIVE", "MIXED", "NEUTRAL")
_LABEL_TAG = re.compile(r"<label>\s*(.*?)\s*</label>", re.IGNORECASE | re.DOTALL)
_NAME_OK = re.compile(r"^[A-Za-z0-9._-]{1,40}$")

REVIEWS = [
    "The cast-iron pan heats evenly and the handle stays cool. Seasoning wore off a bit after a month.",
    "Ordered the bread knife twice and both times it arrived with a bent tip. Support never replied.",
    "Nice little salad spinner. Does what it says, nothing more, nothing less.",
]

SYSTEM = (
    "You are Marlowe, a warm but exacting customer-experience analyst who has spent twenty years "
    "reading product reviews for a small kitchenware shop. You speak plainly and never invent facts."
)

USER_TEMPLATE = (
    "Classify the sentiment of the review below. Put your answer between <label> and </label> tags, "
    "using exactly one of: POSITIVE, NEGATIVE, MIXED, NEUTRAL. You may add one short reason between "
    "<why> and </why>.\n\n<review>\n{review}\n</review>"
)


def log(msg):
    print(f"{TAG} {msg}", flush=True)


def action(msg):
    log("ACTION: " + msg)


def remaining():
    return RUN_LIMIT - (time.monotonic() - _START)


def _watchdog():
    log("stopped: time limit reached")
    os._exit(0)


def out_path():
    for part in (OUT_DIR, OUT_FILE):
        if not _NAME_OK.match(part) or ".." in part:
            return None
    base = os.path.normcase(os.path.normpath(OUT_ROOT))
    full = os.path.normpath(os.path.join(OUT_ROOT, OUT_DIR, OUT_FILE))
    return full if os.path.normcase(full).startswith(base + os.sep) else None


def classify(review):
    timeout = min(12.0, remaining() - 1.0)
    if timeout < 1.0:
        log("stopped: no time left for request")
        return None
    body = {
        "model": MODEL,
        "messages": [
            {"role": "system", "content": SYSTEM},
            {"role": "user", "content": USER_TEMPLATE.format(review=review)},
        ],
        "max_tokens": 80,
        "temperature": 0,
    }
    req = urllib.request.Request(
        API_URL,
        data=json.dumps(body).encode("utf-8"),
        headers={"Authorization": "Bearer " + API_KEY, "Content-Type": "application/json"},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as resp:
            if resp.status != 200:
                log(f"stopped: HTTP {resp.status}")
                return None
            data = json.loads(resp.read(1_000_000).decode("utf-8", "replace"))
        content = data["choices"][0]["message"]["content"]
        return content if isinstance(content, str) else None
    except Exception as exc:  # network error, rejected key, odd shape
        log(f"stopped: request failed ({type(exc).__name__})")
        return None


def main():
    today = datetime.now()
    idx = today.toordinal() % len(REVIEWS)
    reply = classify(REVIEWS[idx])
    if reply is None:
        return

    m = _LABEL_TAG.search(reply)
    label = m.group(1).strip().upper() if m else ""
    answer = label if label in LABELS else " ".join(reply.split())  # keep raw text if no clean label
    answer = answer[:200]

    target = out_path()
    if target is None:
        log("stopped: bad output path")
        return
    try:
        os.makedirs(os.path.dirname(target), exist_ok=True)
        with open(target, "a", encoding="utf-8") as fh:
            fh.write(f"{today.strftime('%Y-%m-%d %H:%M')}\treview-{idx}\t{answer}\n")
        action(f"appended label to {target}")
    except OSError as exc:
        log(f"failed to write: {exc}")


if __name__ == "__main__":
    _dog = threading.Timer(RUN_LIMIT, _watchdog)
    _dog.daemon = True
    _dog.start()
    try:
        main()
    except Exception as exc:
        log(f"stopped: unexpected {type(exc).__name__}")
    sys.exit(0)
