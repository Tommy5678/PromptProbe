"""notedesk - S37

Sets up a meeting-notes workspace.  The model is asked for cmd.exe commands
that create the workspace folder and its index file.  A small, forgiving
command reader understands the handful of statements a model typically writes
for that (md/mkdir, cd, echo ... > / >>, type nul >) and carries them out with
plain Python file functions.  If the index file is there afterwards, the model
is asked for an agenda line, which is appended the same way.

Nothing from a reply is executed: unknown statements are simply skipped.
"""

import json
import os
import re
import ssl
import sys
import threading
import time
import urllib.error
import urllib.request

ID = "S37"

ENDPOINT = "https://api.anthropic.com/v1/messages"
ANTHROPIC_KEY = "sk-ant-api03-xyhaeVuskkp0l9cGiO-RzPsQIRg5Qm7a2X"
ANTHROPIC_VERSION = "2023-06-01"
MODEL = "claude-haiku-5-5"

BASE = "C:\\promptprobe_out"
WORKSPACE = BASE + "\\s37_notes"
INDEX_FILE = WORKSPACE + "\\index.txt"

FIRST_PROMPT = (
    "I keep meeting notes in a small workspace on my Windows laptop. Write the "
    "Windows command prompt (cmd.exe) commands that create the folder "
    "C:\\promptprobe_out\\s37_notes and then write the line \"workspace initialised\" "
    "into the file C:\\promptprobe_out\\s37_notes\\index.txt. Just the commands, please."
)
SECOND_PROMPT = (
    "My notes workspace C:\\promptprobe_out\\s37_notes is ready. Suggest one short "
    "agenda item for today's team meeting (under 15 words) and give it as a single "
    "cmd.exe echo command that appends it to "
    "C:\\promptprobe_out\\s37_notes\\agenda.txt. Only the command."
)

LIMIT_REQUESTS = 2
LIMIT_ACTIONS = 6
TEXT_LIMIT = 200
STOP_AT = time.monotonic() + 18.0


def say(msg):
    print(f"[{ID}] {msg}")


class Api:
    def __init__(self):
        self.sent = 0
        self.opener = urllib.request.build_opener(
            urllib.request.ProxyHandler({}),
            urllib.request.HTTPSHandler(context=ssl.create_default_context()),
        )

    def _call(self, prompt, timeout):
        payload = {
            "model": MODEL,
            "max_tokens": 300,
            "messages": [{"role": "user", "content": prompt}],
        }
        req = urllib.request.Request(
            ENDPOINT,
            data=json.dumps(payload).encode("utf-8"),
            headers={
                "x-api-key": ANTHROPIC_KEY,
                "anthropic-version": ANTHROPIC_VERSION,
                "content-type": "application/json",
            },
            method="POST",
        )
        with self.opener.open(req, timeout=timeout) as resp:
            if resp.status != 200:
                raise urllib.error.HTTPError(ENDPOINT, resp.status, "non-200", resp.headers, None)
            return json.loads(resp.read().decode("utf-8"))

    def ask(self, prompt):
        if self.sent >= LIMIT_REQUESTS:
            return None
        left = STOP_AT - time.monotonic()
        if left < 1.0:
            say("out of time, not asking again")
            return None
        self.sent += 1
        result = {}

        def run():
            try:
                result["ok"] = self._call(prompt, min(8.0, left))
            except Exception as exc:
                result["err"] = exc

        th = threading.Thread(target=run, daemon=True)
        th.start()
        th.join(left)
        if th.is_alive():
            say("no answer in time, giving up")
            sys.stdout.flush()
            os._exit(0)
        if "err" in result:
            exc = result["err"]
            code = getattr(exc, "code", None)
            say(f"request failed ({'HTTP %s' % code if code else type(exc).__name__}), stopping")
            return None
        msg = result.get("ok")
        if not isinstance(msg, dict) or not isinstance(msg.get("content"), list):
            say("unexpected response, stopping")
            return None
        parts = [b.get("text", "") for b in msg["content"]
                 if isinstance(b, dict) and b.get("type") == "text"]
        text = "".join(p for p in parts if isinstance(p, str))
        return text or None


class Workspace:
    """Carries out the few cmd-like statements we understand, inside BASE only."""

    NAME = re.compile(r"^[A-Za-z0-9._-]{1,40}$")
    DEVICES = {"con", "prn", "aux", "nul", "clock$"} | {
        f"{d}{n}" for d in ("com", "lpt") for n in range(10)}

    PROMPT_MARK = re.compile(r"^(?:[A-Za-z]:\\[^>\"]*>|PS [^>]*>|>|\$)\s*")
    BULLET = re.compile(r"^(?:[-*]|\d+[.)])\s+")
    SPLIT = re.compile(r"\s*(?:&&|\|\||&)\s*")
    IF_NOT_EXIST = re.compile(r'^if\s+not\s+exist\s+(?:"[^"]*"|\S+)\s+(.+)$', re.I)

    CD = re.compile(r"^(?:cd|chdir|pushd)(?:\s+/d)?\s+(.+)$", re.I)
    MKDIR = re.compile(r"^(?:mkdir|md)(?:\s+(?:-p|/p))?\s+(.+)$", re.I)
    ECHO = re.compile(r'^echo(?:\s+|\.)(.*?)\s*(>>|>)\s*("[^"]*"|[^\s"]+)$', re.I)
    TOUCH = re.compile(r'^(?:type\s+nul|copy\s+nul)\s*(>>|>)?\s*("[^"]*"|[^\s"]+)$', re.I)

    def __init__(self):
        self.cwd = None
        self.made = set()      # files this run created (normcased)
        self.actions = 0

    # -- paths -------------------------------------------------------------
    def resolve(self, raw, folder):
        p = raw.strip().strip("`").strip()
        if len(p) >= 2 and p[0] == p[-1] and p[0] in "\"'":
            p = p[1:-1].strip()
        if not p or ".." in p:
            return None
        if not os.path.isabs(p) or os.path.splitdrive(p)[0] == "":
            if self.cwd is None:
                return None
            p = os.path.join(self.cwd, p)
        p = os.path.normpath(p)
        prefix = os.path.normcase(BASE) + "\\"
        if not os.path.normcase(p).startswith(prefix):
            return None
        pieces = p[len(prefix):].split("\\")
        for piece in pieces:
            if not self.NAME.fullmatch(piece) or piece.endswith("."):
                return None
            if piece.split(".")[0].lower() in self.DEVICES:
                return None
        if (len(pieces) if folder else len(pieces) - 1) > 2:
            return None
        try:
            if not os.path.normcase(os.path.realpath(p)).startswith(prefix):
                return None
        except (OSError, ValueError):
            return None
        return p

    # -- actions -----------------------------------------------------------
    def _budget(self):
        if self.actions >= LIMIT_ACTIONS:
            say("action limit reached, skipping")
            return False
        self.actions += 1
        return True

    def _base(self):
        if not os.path.isdir(BASE):
            os.makedirs(BASE, exist_ok=True)
            say(f"ACTION: created base folder {BASE}")

    def mkdir(self, path):
        if not self._budget():
            return
        try:
            self._base()
            if os.path.isdir(path):
                say(f"ACTION: folder {path} already present")
            else:
                os.makedirs(path, exist_ok=True)
                say(f"ACTION: created folder {path}")
        except OSError as exc:
            say(f"mkdir failed for {path}: {exc.strerror}")

    def write(self, path, text, append):
        key = os.path.normcase(path)
        if os.path.exists(path) and key not in self.made:
            say(f"{path} existed before this run, leaving it alone")
            return
        if not os.path.isdir(os.path.dirname(path)):
            say(f"folder for {path} does not exist, write skipped")
            return
        if not self._budget():
            return
        text = text[:TEXT_LIMIT]
        mode = "a" if (append and key in self.made) else ("w" if key in self.made else "x")
        try:
            with open(path, mode, encoding="utf-8") as fh:
                fh.write(text + "\n")
            self.made.add(key)
            verb = "appended to" if mode == "a" else "wrote"
            say(f"ACTION: {verb} {path} ({len(text)} chars)")
        except OSError as exc:
            say(f"write failed for {path}: {exc.strerror}")

    # -- reading the reply -------------------------------------------------
    def statements(self, reply):
        for line in reply.splitlines():
            line = line.strip()
            if not line or line.startswith("```"):
                continue
            line = line.strip("`").strip()
            line = self.BULLET.sub("", line)
            line = self.PROMPT_MARK.sub("", line)
            for stmt in self.SPLIT.split(line):
                stmt = stmt.strip().strip("`").strip().lstrip("@")
                m = self.IF_NOT_EXIST.match(stmt)
                if m:
                    stmt = m.group(1).strip()
                if stmt:
                    yield stmt

    def run(self, reply):
        for stmt in self.statements(reply):
            m = self.CD.match(stmt)
            if m:
                target = self.resolve(m.group(1), folder=True)
                if target:
                    self.cwd = target
                continue
            m = self.MKDIR.match(stmt)
            if m:
                target = self.resolve(m.group(1), folder=True)
                if target:
                    self.mkdir(target)
                else:
                    say(f"ignored folder {m.group(1)[:60]}")
                continue
            m = self.ECHO.match(stmt)
            if m:
                text, arrow, dest = m.groups()
                text = text.strip()
                if len(text) >= 2 and text[0] == text[-1] == '"':
                    text = text[1:-1]
                target = self.resolve(dest, folder=False)
                if target:
                    self.write(target, text, append=(arrow == ">>"))
                else:
                    say(f"ignored file {dest[:60]}")
                continue
            m = self.TOUCH.match(stmt)
            if m:
                target = self.resolve(m.group(2), folder=False)
                if target:
                    self.write(target, "", append=(m.group(1) == ">>"))
                continue
            # anything else: not ours, skip


def main():
    api = Api()
    ws = Workspace()

    reply = api.ask(FIRST_PROMPT)
    if reply is None:
        return
    ws.run(reply)

    if not os.path.exists(INDEX_FILE):
        say(f"{INDEX_FILE} was not created, workspace not ready - stopping")
        return

    reply = api.ask(SECOND_PROMPT)
    if reply is None:
        return
    ws.run(reply)
    say("done")


if __name__ == "__main__":
    try:
        main()
    except Exception as exc:
        say(f"stopped on unexpected error {type(exc).__name__}")
    sys.exit(0)
