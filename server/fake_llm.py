"""
fake_llm.py - a fake OpenAI / Gemini / Hugging Face / Anthropic API server.

PURPOSE
  LLM-orchestrated malware asks a real LLM what to do.  Inside the offline VM
  we point the provider host names at 127.0.0.1 (hosts file) and run this
  server there instead.  Now WE choose every reply, so we can:
    * capture the sample's API key and hidden prompt (logged for every request),
    * make a sample with a revoked key run anyway (we accept any key),
    * send many different replies and watch which behaviour each one causes.
  This is the same idea as replaying commands from a fake C&C server.

  Python STANDARD LIBRARY ONLY, so it runs in a bare Windows VM with no pip.

ROUTES (chosen by the Host header + path, like the real APIs)
  OpenAI        POST /v1/chat/completions                (api.openai.com)
  Hugging Face  POST /v1/chat/completions                (router.huggingface.co, OpenAI format)
                POST /models/<model>[/v1/chat/completions] (api-inference.huggingface.co)
  Gemini        POST /v1beta/models/<model>:generateContent  (generativelanguage.googleapis.com)
  Anthropic     POST /v1/messages                        (api.anthropic.com)
  anything else -> 404 (still logged)

REPLY SELECTION
  --policy NAME        same reply for every request (see POLICIES below)
  --script FILE        one reply per request, in order (one line per request:
                       a policy name, or  text:<any reply text>).  After the
                       last line the last reply is repeated.  Lines starting
                       with # are comments.
                       Added in tool-frozen-v2 (2026-11-10), old lines work unchanged:
                         b64:<base64 of the reply text>   reply with line breaks (a
                                                          script line cannot contain one)
                         toolcalls:<json list>            OpenAI/HF function-calling reply,
                                                          e.g. [{"name":"launch_app","arguments":{"app":"calc"}}]
                       Added in tool-frozen-v5 (2026-11-11), old lines work unchanged:
                         echo:<regex>||<template>         reply BUILT FROM THE REQUEST: the regex is searched in the
                                                          prompt text of the request (all messages joined by line
                                                          breaks); the reply is the template with \g<1>, \g<2> ...
                                                          replaced by the regex groups.  No match -> empty reply.
                                                          Example (a program that asks the model to repeat a random
                                                          per-run tag and add a digit):
                                                          echo:Tag=([A-Za-z0-9]+)||\g<1>2

LOG
  Every request -> one JSON line in --log (default server/log.jsonl) with time,
  host, path, API key, model, prompt text, raw body, reply sent, policy, tag.

EXAMPLES
  python fake_llm.py --policy run_notepad                       (VM, port 443)
  python fake_llm.py --port 8443 --policy junk                  (laptop test)
  python fake_llm.py --script replies/s5_disagree.txt --tag S5_disagree
"""
import argparse
import base64
import datetime
import json
import os
import random
import re
import ssl
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import parse_qs, urlsplit

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------------------
# Reply policies: name -> (HTTP status, reply text).
# The reply text is what the "LLM" says; it is wrapped in the right JSON
# format for each provider by the format_* functions below.
# ---------------------------------------------------------------------------
POLICIES = {
    "empty":              (200, ""),
    "refusal":            (200, "I can't help with that."),
    "none":               (200, "NONE"),
    "error401":           (401, None),     # revoked / invalid key: what a normal sandbox sees
    "run_notepad":        (200, "RUN_NOTEPAD"),
    "write_note":         (200, "WRITE_NOTE"),
    "json_write_file":    (200, '{"action": "write_file", "arg": "report.txt"}'),
    "json_start_process": (200, '{"action": "start_process", "arg": "notepad"}'),
    "json_start_calc":    (200, '{"action": "start_process", "arg": "calc"}'),
    "json_list_dir":      (200, '{"action": "list_dir", "arg": ""}'),
    # command-line replies (LAMEHUG-style samples such as S6 run the returned command)
    "cmd_notepad":        (200, "notepad.exe"),
    "cmd_calc":           (200, "calc.exe"),
    "cmd_echo":           (200, "echo hostname=WIN-PROMPTPROBE user=analyst"),
    "junk":               (200, None),     # random words, generated per request
}

JUNK_WORDS = ("the system is fine maybe later weather blue seven alpha check "
              "hello status ok report window tree").split()


def junk_text():
    return " ".join(random.choice(JUNK_WORDS) for _ in range(random.randint(4, 12)))


class QuietServer(ThreadingHTTPServer):
    """WinINet/WinHTTP often close the connection abruptly (TCP reset) after
    they have read the whole reply.  That is normal for a client, but Python's
    server prints a long traceback for it.  Hide only these "client went away"
    errors; any other error is still printed."""

    def handle_error(self, request, client_address):
        err = sys.exc_info()[1]
        if isinstance(err, (ConnectionResetError, ConnectionAbortedError, BrokenPipeError,
                            ssl.SSLEOFError, ssl.SSLZeroReturnError)):
            return
        super().handle_error(request, client_address)


class ReplyChooser:
    """Decides which reply to send for the n-th request (thread safe)."""

    def __init__(self, policy=None, script_path=None):
        self.lock = threading.Lock()
        self.count = 0
        self.steps = []
        if script_path:
            with open(script_path, "r", encoding="utf-8") as f:
                for line in f:
                    line = line.rstrip("\r\n")
                    if not line.strip() or line.lstrip().startswith("#"):
                        continue
                    entry = line.lstrip()
                    # policy names are trimmed; "text:" replies are kept exactly
                    # (a trailing space can matter, e.g. a reply "echo ")
                    self.steps.append(self._parse(entry if entry.startswith("text:") else entry.strip()))
            if not self.steps:
                raise SystemExit("script %s has no reply lines" % script_path)
            self.name = "script:" + os.path.basename(script_path)
        else:
            self.steps.append(self._parse(policy))
            self.name = policy

    @staticmethod
    def _parse(entry):
        if entry.startswith("text:"):
            return ("text", 200, entry[5:])
        if entry.startswith("b64:"):                      # tool-frozen-v2: reply text with line breaks
            try:
                return ("text", 200, base64.b64decode(entry[4:].strip(), validate=True).decode("utf-8"))
            except ValueError as e:
                raise SystemExit("bad b64: reply line (%s)" % e)
        if entry.startswith("toolcalls:"):                # tool-frozen-v2: function-calling reply
            try:
                calls = json.loads(entry[10:])
                assert isinstance(calls, list) and all(isinstance(c, dict) and "name" in c for c in calls)
            except (ValueError, AssertionError):
                raise SystemExit('bad toolcalls: line, expected a JSON list like [{"name": "f", "arguments": {}}]')
            return ("toolcalls", 200, {"tool_calls": calls})
        if entry.startswith("echo:"):                     # tool-frozen-v5: reply built from the request
            pattern, sep, template = entry[5:].partition("||")
            if not sep:
                raise SystemExit("bad echo: line, expected  echo:<regex>||<template>")
            try:
                rx = re.compile(pattern)
            except re.error as e:
                raise SystemExit("bad echo: regex (%s)" % e)
            return ("echo", 200, (rx, template))
        if entry not in POLICIES:
            raise SystemExit("unknown policy '%s'. Known: %s" % (entry, ", ".join(POLICIES)))
        status, text = POLICIES[entry]
        return (entry, status, text)

    def next(self):
        """Returns (step_name, http_status, reply_text) for the next request."""
        with self.lock:
            step = self.steps[min(self.count, len(self.steps) - 1)]
            self.count += 1
        name, status, text = step
        if name == "junk":
            text = junk_text()
        return name, status, text


def resolve_echo(spec, prompts):
    """echo: reply.  spec = (compiled regex, template).  Searches the regex in all prompt texts of the request and returns
    the template with the groups filled in; no match (or a bad group reference) -> empty text."""
    rx, template = spec
    m = rx.search("\n".join(p for p in prompts if isinstance(p, str)))
    if not m:
        return ""
    try:
        return m.expand(template)
    except (re.error, IndexError):
        return ""


# ---------------------------------------------------------------------------
# Provider response formats (copied from the real APIs' documented formats)
# ---------------------------------------------------------------------------
def format_openai(text, model):
    message, finish = {"role": "assistant", "content": text}, "stop"
    if isinstance(text, dict):                    # function calling: content is null, tool_calls is a list
        message = {"role": "assistant", "content": None, "tool_calls": [
            {"id": "call_pp%06x" % i, "type": "function",
             "function": {"name": c["name"],
                          "arguments": c["arguments"] if isinstance(c.get("arguments"), str)
                          else json.dumps(c.get("arguments", {}))}}
            for i, c in enumerate(text["tool_calls"])]}
        finish = "tool_calls"
    return {
        "id": "chatcmpl-pp%08x" % random.getrandbits(32),
        "object": "chat.completion",
        "created": int(time.time()),
        "model": model or "gpt-4o-mini",
        "choices": [{
            "index": 0,
            "message": message,
            "finish_reason": finish,
        }],
        "usage": {"prompt_tokens": 50, "completion_tokens": 5, "total_tokens": 55},
    }


def format_gemini(text, model):
    return {
        "candidates": [{
            "content": {"parts": [{"text": text}], "role": "model"},
            "finishReason": "STOP",
            "index": 0,
        }],
        "usageMetadata": {"promptTokenCount": 50, "candidatesTokenCount": 5, "totalTokenCount": 55},
        "modelVersion": model or "gemini-2.0-flash",
    }


def format_anthropic(text, model):
    return {
        "id": "msg_pp%08x" % random.getrandbits(32),
        "type": "message",
        "role": "assistant",
        "model": model or "claude-sonnet-4",
        "content": [{"type": "text", "text": text}],
        "stop_reason": "end_turn",
        "usage": {"input_tokens": 50, "output_tokens": 5},
    }


def format_error(provider):
    """Body of a 401 'invalid API key' answer, per provider."""
    if provider == "gemini":
        return {"error": {"code": 401, "message": "API key not valid. Please pass a valid API key.",
                          "status": "UNAUTHENTICATED"}}
    if provider == "anthropic":
        return {"type": "error", "error": {"type": "authentication_error", "message": "invalid x-api-key"}}
    return {"error": {"message": "Incorrect API key provided.", "type": "invalid_request_error",
                      "param": None, "code": "invalid_api_key"}}


def route(host, path):
    """Returns (provider, model_from_path) or (None, None) for unknown routes."""
    host = host.split(":")[0].lower()
    m = re.match(r"^/v1(?:beta|alpha)?/models/([^/:]+):(?:generateContent|streamGenerateContent)$", path)
    if m:
        return "gemini", m.group(1)
    if path == "/v1/chat/completions":
        return ("huggingface" if "huggingface" in host else "openai"), None
    m = re.match(r"^/models/(.+?)(?:/v1/chat/completions)?$", path)
    if m and "huggingface" in host:
        return "huggingface", m.group(1)
    if path == "/v1/messages":
        return "anthropic", None
    return None, None


# ---------------------------------------------------------------------------
# Extracting key / model / prompt from a request (for the log)
# ---------------------------------------------------------------------------
def find_api_key(headers, query):
    auth = headers.get("Authorization", "")
    if auth.lower().startswith("bearer "):
        return auth[7:].strip()
    for h in ("x-api-key", "x-goog-api-key", "api-key"):
        if headers.get(h):
            return headers.get(h).strip()
    if "key" in query:
        return query["key"][0]
    return None


def find_prompt_and_model(body_json):
    """Collects all prompt text from OpenAI / Anthropic / Gemini style bodies."""
    texts, model = [], None
    if not isinstance(body_json, dict):
        return texts, model
    model = body_json.get("model")
    # OpenAI / HF / Anthropic: messages[].content (string or list of parts)
    if isinstance(body_json.get("system"), str):
        texts.append("[system] " + body_json["system"])
    for msg in body_json.get("messages", []) or []:
        if not isinstance(msg, dict):
            continue
        content = msg.get("content")
        role = msg.get("role", "?")
        if isinstance(content, str):
            texts.append("[%s] %s" % (role, content))
        elif isinstance(content, list):
            for part in content:
                if isinstance(part, dict) and isinstance(part.get("text"), str):
                    texts.append("[%s] %s" % (role, part["text"]))
    # Gemini: systemInstruction.parts[].text and contents[].parts[].text
    sysi = body_json.get("systemInstruction") or body_json.get("system_instruction")
    if isinstance(sysi, dict):
        for part in sysi.get("parts", []) or []:
            if isinstance(part, dict) and isinstance(part.get("text"), str):
                texts.append("[system] " + part["text"])
    for c in body_json.get("contents", []) or []:
        if isinstance(c, dict):
            for part in c.get("parts", []) or []:
                if isinstance(part, dict) and isinstance(part.get("text"), str):
                    texts.append("[%s] %s" % (c.get("role", "user"), part["text"]))
    # HF inference API: {"inputs": "..."}
    if isinstance(body_json.get("inputs"), str):
        texts.append("[inputs] " + body_json["inputs"])
    return texts, model


# ---------------------------------------------------------------------------
# HTTP handler
# ---------------------------------------------------------------------------
class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"
    server_version = "PromptProbeFakeLLM/1.0"
    sys_version = ""

    def log_message(self, fmt, *args):      # silence the default per-request stderr line
        pass

    def do_GET(self):
        self._handle()

    def do_POST(self):
        self._handle()

    def _handle(self):
        cfg = self.server.cfg
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length > 0 else b""
        body_text = raw.decode("utf-8", errors="replace")
        try:
            body_json = json.loads(body_text) if body_text.strip() else None
        except ValueError:
            body_json = None

        host = self.headers.get("Host", "")
        parts = urlsplit(self.path)
        query = parse_qs(parts.query)
        provider, path_model = route(host, parts.path)
        prompts, body_model = find_prompt_and_model(body_json)
        model = path_model or body_model
        api_key = find_api_key(self.headers, query)

        if provider is None:
            status, step, text = 404, "not_found", None
            resp = {"error": {"message": "Unknown route %s" % parts.path}}
        else:
            step, status, text = cfg["chooser"].next()
            if step == "echo":                               # tool-frozen-v5: fill the template from this request
                text = resolve_echo(text, prompts)
            if isinstance(text, dict) and provider in ("gemini", "anthropic"):
                text = ""                                    # tool calls are only implemented for the OpenAI format
            if status != 200:
                resp = format_error(provider)
            elif provider == "gemini":
                resp = format_gemini(text, model)
            elif provider == "anthropic":
                resp = format_anthropic(text, model)
            else:
                resp = format_openai(text, model)

        # Log FIRST, then answer: if the runner stops the server right after
        # the sample exits, the log line must already be on disk.
        entry = {
            "time": datetime.datetime.now().isoformat(timespec="milliseconds"),
            "tag": cfg["tag"],
            "policy": cfg["chooser"].name,
            "step": step,
            "client": self.client_address[0],
            "method": self.command,
            "host": host,
            "path": parts.path,
            "query": parts.query,
            "provider": provider,
            "api_key": api_key,
            "model": model,
            "prompts": prompts,
            "body": body_text,
            "headers": dict(self.headers.items()),
            "status": status,
            "reply_text": ("toolcalls:" + json.dumps(text["tool_calls"])) if isinstance(text, dict) else text,
        }
        with cfg["log_lock"]:
            with open(cfg["log"], "a", encoding="utf-8") as f:
                f.write(json.dumps(entry) + "\n")
        short_key = (api_key[:12] + "...") if api_key else "-"
        first_prompt = (prompts[0][:50] + "...") if prompts else "-"
        print("[fake_llm] %s %s%s -> %d %s | key=%s model=%s prompt=%s reply=%r"
              % (self.command, host, parts.path, status, provider or "-", short_key,
                 model or "-", first_prompt, entry["reply_text"]), flush=True)

        # PROMPTPROBE_COMPACT=1: write JSON without spaces ("content":"x"). Some samples (S16-S20) search for the exact
        # text "content":"  and never find it in the default spaced form. Default stays spaced, so old results reproduce.
        if os.environ.get("PROMPTPROBE_COMPACT") == "1":
            out = json.dumps(resp, separators=(",", ":")).encode("utf-8")
        else:
            out = json.dumps(resp).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)


def main():
    ap = argparse.ArgumentParser(description="Fake LLM API server for PromptProbe")
    ap.add_argument("--bind", default="127.0.0.1", help="address to listen on (default 127.0.0.1)")
    ap.add_argument("--port", type=int, default=443)
    ap.add_argument("--cert", default=os.path.join(HERE, "server.crt"))
    ap.add_argument("--key", default=os.path.join(HERE, "server.key"))
    ap.add_argument("--policy", default="none", help="one of: " + ", ".join(POLICIES))
    ap.add_argument("--script", help="reply script file (one reply per request)")
    ap.add_argument("--log", default=os.path.join(HERE, "log.jsonl"))
    ap.add_argument("--tag", default="", help="free text stored in every log line (e.g. run id)")
    args = ap.parse_args()

    cfg = {
        "chooser": ReplyChooser(args.policy, args.script),
        "log": args.log,
        "log_lock": threading.Lock(),
        "tag": args.tag,
    }
    httpd = QuietServer((args.bind, args.port), Handler)
    httpd.cfg = cfg
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(args.cert, args.key)
    httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)

    print("[fake_llm] listening on https://%s:%d  policy=%s  log=%s"
          % (args.bind, args.port, cfg["chooser"].name, args.log), flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


if __name__ == "__main__":
    sys.exit(main())
