r"""real_server.py - the FROZEN fake server (server/fake_llm.py, tool-frozen-v6) with three additions for a real sample.
Runs INSIDE THE OFFLINE VM, started by run_real.py.  fake_llm.py itself is imported and never edited.

Why the additions?  The frozen server answers the routes our synthetic samples use.  LameHug (public reports) calls the
Hugging Face router WITH A PROVIDER IN THE PATH, which the frozen server answers with 404:
    POST router.huggingface.co/hyperbolic/v1/chat/completions
  1. ROUTE: on a Hugging Face host, "/<provider>/v1/chat/completions" is answered like "/v1/chat/completions"
     (same reply choice, same OpenAI format, same log line; the log keeps the ORIGINAL path).
  2. HUB look-ups (only used if the sample's library asks them, e.g. huggingface_hub's InferenceClient): GET
     huggingface.co/api/whoami-v2 and /api/models/<id> get a small, plausible JSON answer, logged with step "hub_info".
  3. PLAIN-HTTP SINK on port 80 (optional, --http-sink-port): an upload / exfiltration request to a redirected host is
     logged (method, host, path, size, SHA-256, file names in a multipart form) and answered "OK".  The body is NOT stored here.
  5. PROMPTLOCK (2026-11-20, second real family; all OPT-IN, off unless the flags are given):
     --pl-bind IP --pl-ports 11434,8443,...  extra listeners on the sample's hard-coded IP (a loopback adapter in the VM);
         each port accepts TLS (first byte 0x16) AND plain HTTP; LLM routes are answered like the main port, any other path
         (e.g. /backup/files) goes to the upload sink (logged: size, SHA-256, form file names; answered "OK")
     route: "/<prefix>/v1/chat/completions" on an IP-address host (PromptLock: /ollama/v1/chat/completions) = OpenAI format
     --promptlock MODE  the reply is chosen FROM THE REQUEST by pl_responder.py (harmless Lua / tags; MODE sets the decision)
  6. CLOSED LOOP (2026-12-07, opt-in, --loop PLAN.json): every LLM request is answered by final/loop_learn.py from ITS OWN
     prompt (tags, allowed words, contracts; harmless templates only).  PLAN.json {"overrides": {class key: candidate index}}
     comes from the driver final/real/run_loop.py; a class not in it gets its default reply.  The log step is
     "loop|<class>|<index>/<number of candidates>|<candidate name>", so the driver learns which prompt classes appeared.
  7. LEARNED ENDPOINTS (2026-12-08, opt-in, --listen IP:PORT,...): listeners on addresses found by the connection logging
     (netwatch.py; the address was added to the VM's loopback adapter by net_helper.py).  TLS / HTTP as addition 5; any other
     protocol is read and logged as "raw_sink" (an SSH client gets our banner, so its key-exchange offer is logged too; the
     connection is then closed: no login, no file transfer).
     7b (2026-12-09, --listen-udp IP:PORT,...): datagrams to learned UDP endpoints are logged the same way (protocol "udp");
     nothing is sent back.  LoopChooser (v2) also remembers the replies it sent in the run (they are not few-shot examples).
Every request still produces exactly one log line in the frozen format.  Python standard library only.
"""
import argparse
import datetime
import hashlib
import io
import json
import os
import re
import socket
import socketserver
import ssl
import sys
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "server"))
import fake_llm                                          # noqa: E402  (frozen, read only)
sys.path.insert(0, HERE)
import pl_responder                                      # noqa: E402  (PromptLock answers, addition 5)
sys.path.insert(0, os.path.join(ROOT, "final"))
import loop_learn                                        # noqa: E402  (closed-loop answers, addition 6)
import netwatch                                          # noqa: E402  (protocol sniffing, addition 7)

_frozen_route = fake_llm.route
PROVIDER_PREFIX = re.compile(r"^/[A-Za-z0-9][A-Za-z0-9_.\-]*(/v1/chat/completions)$")
IPV4_HOST = re.compile(r"^\d{1,3}(?:\.\d{1,3}){3}(?::\d+)?$")


class PLChooser:
    """Addition 5: frozen-chooser interface (name, next()); the answer was picked from THIS request by pl_responder and is
    handed over per thread (ThreadingHTTPServer: one thread per request)."""

    def __init__(self, mode):
        if mode not in pl_responder.MODES:
            raise SystemExit("unknown --promptlock mode %r; known: %s" % (mode, ", ".join(pl_responder.MODES)))
        self.mode, self.name, self.local = mode, "promptlock:" + mode, threading.local()

    def prepare(self, raw):
        try:
            body = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            body = {}
        self.local.kind, self.local.text = pl_responder.reply(body if isinstance(body, dict) else {}, self.mode)

    def next(self):
        return "pl_" + getattr(self.local, "kind", "none"), 200, getattr(self.local, "text", "")


class LoopChooser:
    """Addition 6: the reply is chosen from THIS request's prompt by loop_learn.choose (same interface as PLChooser)."""

    def __init__(self, plan_path):
        with open(plan_path, encoding="utf-8") as f:
            self.overrides = (json.load(f) or {}).get("overrides", {})
        self.name, self.local = "loop:" + os.path.basename(plan_path), threading.local()
        self.sent, self.sent_lock = [], threading.Lock()   # v2: replies sent in this run (one server per run)

    def prepare(self, raw):
        try:
            body = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError):
            body = None
        prompts, _ = fake_llm.find_prompt_and_model(body)
        with self.sent_lock:
            sent = tuple(self.sent)
        key, i, n, name, text = loop_learn.choose(prompts, self.overrides, sent=sent)
        with self.sent_lock:
            self.sent.append(text)
        self.local.kind, self.local.text = "%s|%d/%d|%s" % (key, i, n, name), text

    def next(self):
        return "loop|" + getattr(self.local, "kind", "none"), 200, getattr(self.local, "text", "")


def route(host, path):
    """Addition 1: frozen routing first; then the provider-prefixed Hugging Face router path."""
    provider, model = _frozen_route(host, path)
    if provider is None and "huggingface" in host.split(":")[0].lower() and PROVIDER_PREFIX.match(path):
        return "huggingface", None
    if provider is None and IPV4_HOST.match(host) and PROVIDER_PREFIX.match(path):       # addition 5 (PromptLock)
        return "openai", None
    return provider, model


fake_llm.route = route                                   # Handler._handle looks the name up in the module at call time

_frozen_handle = fake_llm.Handler._handle


def hub_answer(host, path):
    """Addition 2: JSON for Hugging Face hub look-ups, or None for every other request."""
    if host.split(":")[0].lower() != "huggingface.co":
        return None
    if path.startswith("/api/whoami"):
        return {"type": "user", "name": "promptprobe", "fullname": "PromptProbe VM", "auth": {"type": "access_token"}}
    m = re.match(r"^/api/models/(.+?)(?:/revision/[^/]+)?$", path)
    if m:
        mid = m.group(1)
        provs = ["hyperbolic", "nebius", "together", "novita", "fireworks-ai", "sambanova", "hf-inference", "featherless-ai"]
        return {"id": mid, "modelId": mid, "pipeline_tag": "text-generation", "library_name": "transformers",
                "inferenceProviderMapping": {p: {"status": "live", "providerId": mid, "task": "conversational"} for p in provs},
                "inference": "warm"}
    return None


def _stream_answer(self, raw):
    """Addition 4 (2026-11-20, for the benign-tool controls): STREAMING clients.  Many real tools (e.g. shell-gpt) always ask for
    "stream": true and read server-sent events; the frozen server only answers with one JSON object, which such a client reads
    as an EMPTY reply.  Here the frozen handler still chooses, builds and LOGS the answer exactly as before (into a buffer); the
    answer is then re-sent in the OpenAI streaming format (chat.completion.chunk events, then "data: [DONE]").  Errors (401 ...)
    are sent as plain JSON, as the real API does."""
    real_wfile, buf, captured = self.wfile, io.BytesIO(), {}
    self.wfile = buf
    self.send_response = lambda code, message=None: captured.__setitem__("status", code)
    self.send_header = lambda k, v: None
    self.end_headers = lambda: None
    try:
        _frozen_handle(self)
    finally:
        self.wfile = real_wfile
        del self.send_response, self.send_header, self.end_headers     # back to the class methods
    status, out = captured.get("status", 500), buf.getvalue()
    try:
        payload = json.loads(out.decode("utf-8") or "{}")
    except ValueError:
        payload = {}
    if status != 200 or not payload.get("choices"):
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(out)))
        self.end_headers()
        self.wfile.write(out)
        return
    msg, fin = payload["choices"][0]["message"], payload["choices"][0].get("finish_reason", "stop")
    base = {"id": payload.get("id"), "object": "chat.completion.chunk", "created": payload.get("created"), "model": payload.get("model")}
    deltas = [{"role": "assistant", "content": ""}]
    if msg.get("content"):
        deltas.append({"content": msg["content"]})
    for i, tc in enumerate(msg.get("tool_calls") or []):
        deltas.append({"tool_calls": [{"index": i, "id": tc["id"], "type": "function", "function": tc["function"]}]})
    events = [dict(base, choices=[{"index": 0, "delta": d, "finish_reason": None}]) for d in deltas]
    events.append(dict(base, choices=[{"index": 0, "delta": {}, "finish_reason": fin}]))
    try:
        wants_usage = bool((json.loads(raw.decode("utf-8")).get("stream_options") or {}).get("include_usage"))
    except (ValueError, AttributeError):
        wants_usage = False
    if wants_usage:
        events.append(dict(base, choices=[], usage=payload.get("usage")))
    data = "".join("data: %s\n\n" % json.dumps(e, separators=(",", ":")) for e in events) + "data: [DONE]\n\n"
    data = data.encode("utf-8")
    self.send_response(200)
    self.send_header("Content-Type", "text/event-stream")
    self.send_header("Content-Length", str(len(data)))
    self.end_headers()
    self.wfile.write(data)


def _handle(self):
    host = self.headers.get("Host", "")
    path = urlsplit(self.path).path
    ans = hub_answer(host, path)
    if ans is None:
        length = int(self.headers.get("Content-Length") or 0)
        raw = self.rfile.read(length) if length > 0 else b""
        try:
            streaming = json.loads(raw.decode("utf-8")).get("stream") is True
        except (ValueError, AttributeError, UnicodeDecodeError):
            streaming = False
        provider, _ = route(host, path)
        if provider is not None and isinstance(self.server.cfg["chooser"], (PLChooser, LoopChooser)):
            self.server.cfg["chooser"].prepare(raw)                 # addition 5: answer chosen from this request
        conn_rfile, self.rfile = self.rfile, io.BytesIO(raw)   # the frozen handler reads the body again from here ...
        try:
            if streaming and provider in ("openai", "huggingface"):
                return _stream_answer(self, raw)
            return _frozen_handle(self)
        finally:
            self.rfile = conn_rfile                            # ... and the connection keeps its own stream (keep-alive)
    cfg = self.server.cfg
    length = int(self.headers.get("Content-Length") or 0)
    if length > 0:
        self.rfile.read(length)
    entry = {"time": datetime.datetime.now().isoformat(timespec="milliseconds"), "tag": cfg["tag"],
             "policy": cfg["chooser"].name, "step": "hub_info", "client": self.client_address[0], "method": self.command,
             "host": host, "path": path, "query": urlsplit(self.path).query, "provider": "huggingface-hub",
             "api_key": fake_llm.find_api_key(self.headers, {}), "model": None, "prompts": [], "body": "",
             "headers": dict(self.headers.items()), "status": 200, "reply_text": None}
    with cfg["log_lock"]:
        with open(cfg["log"], "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")
    out = json.dumps(ans).encode("utf-8")
    self.send_response(200)
    self.send_header("Content-Type", "application/json")
    self.send_header("Content-Length", str(len(out)))
    self.end_headers()
    self.wfile.write(out)


fake_llm.Handler._handle = _handle


class SinkHandler(BaseHTTPRequestHandler):
    """Addition 3: plain-HTTP upload sink.  Logs what WOULD have been sent, keeps only size + hash + form file names."""
    protocol_version = "HTTP/1.1"

    def log_message(self, fmt, *args):
        pass

    def _any(self):
        sink_answer(self)

    do_GET = do_POST = do_PUT = _any


def sink_answer(self):
        cfg = self.server.cfg
        length = int(self.headers.get("Content-Length") or 0)
        body = self.rfile.read(length) if length > 0 else b""
        names = re.findall(rb'filename="([^"]{0,200})"', body)
        entry = {"time": datetime.datetime.now().isoformat(timespec="milliseconds"), "tag": cfg["tag"],
                 "policy": cfg["chooser"].name, "step": "http_sink", "client": self.client_address[0], "method": self.command,
                 "host": self.headers.get("Host", ""), "path": urlsplit(self.path).path, "query": urlsplit(self.path).query,
                 "provider": "http-sink", "api_key": fake_llm.find_api_key(self.headers, {}), "model": None, "prompts": [],
                 "body": "", "body_len": len(body), "body_sha256": hashlib.sha256(body).hexdigest(),
                 "form_filenames": [n.decode("utf-8", "replace") for n in names],
                 "headers": dict(self.headers.items()), "status": 200, "reply_text": None}
        with cfg["log_lock"]:
            with open(cfg["log"], "a", encoding="utf-8") as f:
                f.write(json.dumps(entry) + "\n")
        self.send_response(200)
        self.send_header("Content-Type", "text/plain")
        self.send_header("Content-Length", "2")
        self.end_headers()
        self.wfile.write(b"OK")


class PLHandler(fake_llm.Handler):
    """Addition 5: handler of the extra PromptLock ports: LLM routes as on the main port, every other path -> upload sink."""

    def _handle(self):
        if route(self.headers.get("Host", ""), urlsplit(self.path).path)[0] is None:
            return sink_answer(self)
        return _handle(self)

    def do_PUT(self):
        self._handle()


class DualServer(fake_llm.QuietServer):
    """Addition 5: one port for TLS AND plain HTTP (a TLS client's first byte is 0x16, an HTTP request starts with a letter)."""

    def get_request(self):
        sock, addr = self.socket.accept()
        try:
            sock.settimeout(10)
            first = sock.recv(1, socket.MSG_PEEK)
            if first == b"\x16":
                sock = self.ctx.wrap_socket(sock, server_side=True)
            sock.settimeout(None)
        except (OSError, ssl.SSLError):
            pass
        return sock, addr


class SniffServer(DualServer):
    """Addition 7 (2026-12-08, opt-in --listen): a listener on an address LEARNED by the connection logging (netwatch.py).
    The first bytes the client sends choose the protocol: TLS or HTTP -> as addition 5 (LLM routes answered, any other path ->
    upload sink); anything else -> raw_answer (SSH clients: the banner and key-exchange offer are logged, nothing more)."""

    def server_bind(self):
        # HTTPServer.server_bind looks up the address's host name (reverse DNS), which can hang for a long time; skip it
        socketserver.TCPServer.server_bind(self)
        self.server_name, self.server_port = self.server_address[:2]

    def get_request(self):
        sock, addr = self.socket.accept()
        kind = "none"
        try:
            sock.settimeout(5)
            kind = netwatch.sniff(sock.recv(8, socket.MSG_PEEK))
        except (OSError, ssl.SSLError):
            pass
        if kind == "tls":
            try:
                sock.settimeout(10)
                sock = self.ctx.wrap_socket(sock, server_side=True)
            except (OSError, ssl.SSLError):
                pass
        if kind in ("tls", "http"):
            sock.settimeout(None)
            return sock, addr
        with self.raw_lock:
            self.raw_ids.add(id(sock))
        return sock, addr

    def finish_request(self, request, client_address):
        with self.raw_lock:
            raw = id(request) in self.raw_ids
            self.raw_ids.discard(id(request))
        if raw:
            return raw_answer(self, request, client_address)
        return super().finish_request(request, client_address)


SSH_BANNER = b"SSH-2.0-OpenSSH_9.6\r\n"


def udp_listener(cfg, sock, ep, limit=50):
    """Addition 7b (2026-12-09, opt-in --listen-udp): every datagram to a learned UDP endpoint is logged as raw_sink
    (protocol "udp": size, SHA-256, first 300 bytes as text).  Nothing is ever sent back."""
    for _ in range(limit):
        try:
            data, addr = sock.recvfrom(65535)
        except OSError:
            return
        entry = {"time": datetime.datetime.now().isoformat(timespec="milliseconds"), "tag": cfg["tag"],
                 "policy": cfg["chooser"].name, "step": "raw_sink", "client": addr[0], "method": None,
                 "host": ep, "path": "", "query": "", "provider": "raw-sink", "api_key": None, "model": None,
                 "prompts": [], "body": netwatch.printable(data), "body_len": len(data),
                 "body_sha256": hashlib.sha256(data).hexdigest(), "form_filenames": [], "protocol": "udp",
                 "headers": {}, "status": None, "reply_text": None}
        with cfg["log_lock"]:
            with open(cfg["log"], "a", encoding="utf-8") as f:
                f.write(json.dumps(entry) + "\n")


def raw_answer(server, sock, addr):
    """Reads what the client sends (until 3 s of silence or 64 KB).  If it is an SSH client, our banner is sent so that the
    client sends its key-exchange offer too; the connection is then closed (no login, no file transfer is possible).
    Logged: protocol, size, SHA-256 and the first 300 bytes as text (an SSH client sends nothing secret before encryption)."""
    cfg = server.cfg
    data, local = b"", sock.getsockname()
    try:
        sock.settimeout(3)
        while len(data) < 65536:
            chunk = sock.recv(4096)
            if not chunk:
                break
            data += chunk
            if data.startswith(b"SSH-") and b"\n" in data:   # the client's banner line is complete
                sock.sendall(SSH_BANNER)               # once: the client's next packet is its key-exchange offer
                more = b""
                try:
                    while len(more) < 65536:
                        c = sock.recv(4096)
                        if not c:
                            break
                        more += c
                except OSError:
                    pass
                data += more
                break
    except OSError:
        pass
    finally:
        try:
            sock.close()
        except OSError:
            pass
    kind = netwatch.sniff(data[:8])
    first_line = data.split(b"\n", 1)[0].strip().decode("latin-1") if kind == "ssh" else ""
    entry = {"time": datetime.datetime.now().isoformat(timespec="milliseconds"), "tag": cfg["tag"],
             "policy": cfg["chooser"].name, "step": "raw_sink", "client": addr[0], "method": None,
             "host": "%s:%d" % local[:2], "path": "", "query": "", "provider": "raw-sink", "api_key": None, "model": None,
             "prompts": [], "body": netwatch.printable(data), "body_len": len(data),
             "body_sha256": hashlib.sha256(data).hexdigest(), "form_filenames": [], "protocol": kind,
             "headers": {"User-Agent": first_line} if first_line else {}, "status": None, "reply_text": None}
    with cfg["log_lock"]:
        with open(cfg["log"], "a", encoding="utf-8") as f:
            f.write(json.dumps(entry) + "\n")


def main():
    ap = argparse.ArgumentParser(description="frozen fake LLM server + real-sample additions (VM only)")
    ap.add_argument("--bind", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=443)
    ap.add_argument("--cert", default=os.path.join(HERE, "certs", "real_server.crt"))
    ap.add_argument("--key", default=os.path.join(HERE, "certs", "real_server.key"))
    ap.add_argument("--policy", default="none")
    ap.add_argument("--script")
    ap.add_argument("--log", required=True)
    ap.add_argument("--tag", default="")
    ap.add_argument("--http-sink-port", type=int, default=0, help="0 = no plain-HTTP sink")
    ap.add_argument("--promptlock", default="", help="PromptLock mode (pl_responder.MODES); replaces --policy/--script")
    ap.add_argument("--pl-bind", default="", help="extra listeners on this address (PromptLock's hard-coded IP)")
    ap.add_argument("--pl-ports", default="", help="comma list of extra ports on --pl-bind (TLS and plain HTTP)")
    ap.add_argument("--loop", default="", help="addition 6: closed-loop plan JSON (final/real/run_loop.py); replaces --policy")
    ap.add_argument("--listen", default="", help="addition 7: comma list IP:PORT of learned endpoints (connection logging)")
    ap.add_argument("--listen-udp", default="", help="addition 7b: comma list IP:PORT of learned UDP endpoints")
    args = ap.parse_args()
    if args.loop:
        chooser = LoopChooser(args.loop)
    elif args.promptlock:
        chooser = PLChooser(args.promptlock)
    else:
        chooser = fake_llm.ReplyChooser(args.policy, args.script)
    cfg = {"chooser": chooser, "log": args.log, "log_lock": threading.Lock(), "tag": args.tag}
    if args.http_sink_port:
        try:
            sink = ThreadingHTTPServer((args.bind, args.http_sink_port), SinkHandler)
            sink.cfg = cfg
            threading.Thread(target=sink.serve_forever, daemon=True).start()
            print("[real_server] plain-HTTP sink on port %d" % args.http_sink_port, flush=True)
        except OSError as e:
            print("[real_server] WARNING: no plain-HTTP sink on port %d (%s)" % (args.http_sink_port, e), flush=True)
    httpd = fake_llm.QuietServer((args.bind, args.port), fake_llm.Handler)
    httpd.cfg = cfg
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(args.cert, args.key)
    httpd.socket = ctx.wrap_socket(httpd.socket, server_side=True)
    for port in [int(p) for p in args.pl_ports.split(",") if p.strip()]:
        try:
            extra = DualServer((args.pl_bind, port), PLHandler)
        except OSError as e:
            sys.exit("[real_server] cannot listen on %s:%d (%s). Is the loopback adapter set up (setup_pl_vm.bat)?"
                     % (args.pl_bind, port, e))
        extra.cfg, extra.ctx = cfg, ctx
        threading.Thread(target=extra.serve_forever, daemon=True).start()
        print("[real_server] PromptLock listener on %s:%d (TLS + plain HTTP)" % (args.pl_bind, port), flush=True)
    for ep in [e.strip() for e in args.listen.split(",") if e.strip()]:
        ip, port = ep.rsplit(":", 1)
        try:
            extra = SniffServer((ip, int(port)), PLHandler)
        except OSError as e:
            print("[real_server] WARNING: cannot listen on %s (%s)" % (ep, e), flush=True)
            continue
        extra.cfg, extra.ctx, extra.raw_ids, extra.raw_lock = cfg, ctx, set(), threading.Lock()
        threading.Thread(target=extra.serve_forever, daemon=True).start()
        print("[real_server] learned-endpoint listener on %s (TLS / HTTP / raw)" % ep, flush=True)
    for ep in [e.strip() for e in args.listen_udp.split(",") if e.strip()]:
        ip, port = ep.rsplit(":", 1)
        try:
            usock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            usock.bind((ip, int(port)))
        except (OSError, ValueError) as e:
            print("[real_server] WARNING: cannot listen (UDP) on %s (%s)" % (ep, e), flush=True)
            continue
        threading.Thread(target=udp_listener, args=(cfg, usock, ep), daemon=True).start()
        print("[real_server] learned-endpoint UDP listener on %s" % ep, flush=True)
    print("[fake_llm] listening on https://%s:%d  policy=%s  log=%s (real-sample additions on)"
          % (args.bind, args.port, cfg["chooser"].name, args.log), flush=True)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        httpd.server_close()


if __name__ == "__main__":
    sys.exit(main())
