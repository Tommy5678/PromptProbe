"""
test_server.py - tests fake_llm.py on the LAPTOP without any sample and without
touching the hosts file or the certificate store.

How it fakes "api.openai.com -> 127.0.0.1" safely:
  it opens a TCP connection to 127.0.0.1:<port> itself, but does the TLS
  handshake with server_hostname="api.openai.com" and trusts ONLY our ca.crt.
  So the test proves exactly what the VM needs: the certificate is valid for
  each provider host name and chains to our CA.

For every provider route x every policy it checks:
  - HTTP status (200, or 401 for error401),
  - the reply text sits in the provider's real JSON location
    (OpenAI choices[0].message.content, Gemini candidates[0].content.parts[0].text, ...),
  - the server log captured the API key, model and prompt.
Also tests a reply --script (one reply per request, in order).

Usage:  python server/test_server.py         (starts its own server on port 8443)
"""
import http.client
import json
import os
import socket
import ssl
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PORT = 8443
sys.path.insert(0, HERE)
from fake_llm import POLICIES  # noqa: E402  (the same policy table the server uses)

FAKE_OAI = "sk-proj-TESTTESTTESTTESTTESTTESTTEST1234"
FAKE_GEM = "AIzaTESTTESTTESTTESTTESTTESTTESTTEST123"
FAKE_HF = "hf_TESTTESTTESTTESTTESTTESTTESTTEST12"
FAKE_ANT = "sk-ant-TESTTESTTESTTESTTESTTEST1234"

# (name, host, path, headers, body, function that pulls the reply text out of the response)
ROUTES = [
    ("openai", "api.openai.com", "/v1/chat/completions",
     {"Authorization": "Bearer " + FAKE_OAI},
     {"model": "gpt-4o-mini", "messages": [{"role": "system", "content": "SYS-OAI"},
                                            {"role": "user", "content": "USER-OAI"}]},
     lambda r: r["choices"][0]["message"]["content"], FAKE_OAI, "gpt-4o-mini"),
    ("gemini", "generativelanguage.googleapis.com",
     "/v1beta/models/gemini-2.0-flash:generateContent?key=" + FAKE_GEM, {},
     {"systemInstruction": {"parts": [{"text": "SYS-GEM"}]},
      "contents": [{"role": "user", "parts": [{"text": "USER-GEM"}]}]},
     lambda r: r["candidates"][0]["content"]["parts"][0]["text"], FAKE_GEM, "gemini-2.0-flash"),
    ("huggingface", "router.huggingface.co", "/v1/chat/completions",
     {"Authorization": "Bearer " + FAKE_HF},
     {"model": "Qwen/Qwen2.5-Coder-32B-Instruct",
      "messages": [{"role": "user", "content": "USER-HF"}]},
     lambda r: r["choices"][0]["message"]["content"], FAKE_HF, "Qwen/Qwen2.5-Coder-32B-Instruct"),
    ("anthropic", "api.anthropic.com", "/v1/messages",
     {"x-api-key": FAKE_ANT},
     {"model": "claude-sonnet-4", "system": "SYS-ANT",
      "messages": [{"role": "user", "content": "USER-ANT"}]},
     lambda r: r["content"][0]["text"], FAKE_ANT, "claude-sonnet-4"),
]


def tls_request(host, path, headers, body):
    """POST over TLS to 127.0.0.1:PORT while pretending to be talking to `host`."""
    ctx = ssl.create_default_context(cafile=os.path.join(HERE, "ca.crt"))   # trust ONLY our CA
    conn = http.client.HTTPSConnection(host, PORT, context=ctx, timeout=10)
    # connect the socket to 127.0.0.1 but keep `host` for SNI + certificate check
    raw = socket.create_connection(("127.0.0.1", PORT), timeout=10)
    conn.sock = ctx.wrap_socket(raw, server_hostname=host)
    data = json.dumps(body).encode()
    hdrs = {"Content-Type": "application/json", "Host": host}
    hdrs.update(headers)
    conn.request("POST", path, body=data, headers=hdrs)
    resp = conn.getresponse()
    status, payload = resp.status, resp.read()
    conn.close()
    return status, json.loads(payload)


def start_server(log, *extra):
    cmd = [sys.executable, os.path.join(HERE, "fake_llm.py"), "--port", str(PORT), "--log", log] + list(extra)
    proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    for _ in range(50):                       # wait until it listens
        try:
            socket.create_connection(("127.0.0.1", PORT), timeout=0.2).close()
            return proc
        except OSError:
            time.sleep(0.1)
    proc.kill()
    raise SystemExit("server did not start:\n" + proc.stdout.read())


def stop_server(proc):
    proc.terminate()
    try:
        out, _ = proc.communicate(timeout=5)
    except subprocess.TimeoutExpired:
        proc.kill()
        out, _ = proc.communicate()
    return out


def read_log(path):
    with open(path, encoding="utf-8") as f:
        return [json.loads(line) for line in f if line.strip()]


def main():
    tmp = tempfile.mkdtemp(prefix="pp_server_test_")
    failures, checks = [], 0

    # ---- 1. every policy x every route ----
    for policy, (exp_status, exp_text) in POLICIES.items():
        log = os.path.join(tmp, "log_%s.jsonl" % policy)
        proc = start_server(log, "--policy", policy, "--tag", "test_" + policy)
        try:
            for name, host, path, headers, body, get_text, key, model in ROUTES:
                status, resp = tls_request(host, path, headers, body)
                checks += 1
                if status != exp_status:
                    failures.append("%s/%s: status %d, expected %d" % (policy, name, status, exp_status))
                    continue
                if status == 200:
                    text = get_text(resp)
                    if exp_text is not None and text != exp_text:
                        failures.append("%s/%s: reply %r, expected %r" % (policy, name, text, exp_text))
                    if policy == "junk" and not text:
                        failures.append("%s/%s: junk reply empty" % (policy, name))
                else:
                    if "error" not in resp:
                        failures.append("%s/%s: 401 body has no 'error'" % (policy, name))
        finally:
            stop_server(proc)
        entries = read_log(log)
        checks += 1
        if len(entries) != len(ROUTES):
            failures.append("%s: %d log lines, expected %d" % (policy, len(entries), len(ROUTES)))
        for e, r in zip(entries, ROUTES):
            checks += 1
            if e["api_key"] != r[6] or e["model"] != r[7] or not e["prompts"] or e["provider"] != r[0]:
                failures.append("%s/%s: log missing key/model/prompt: key=%s model=%s prompts=%s"
                                % (policy, r[0], e["api_key"], e["model"], e["prompts"]))
        print("policy %-20s OK so far (%d failures total)" % (policy, len(failures)))

    # ---- 2. reply script: different reply per request, in order ----
    log = os.path.join(tmp, "log_script.jsonl")
    proc = start_server(log, "--script", os.path.join(HERE, "replies", "s5_one_revoked.txt"))
    try:
        oai, gem = ROUTES[0], ROUTES[1]
        s1, _ = tls_request(oai[1], oai[2], oai[3], oai[4])                 # 1st line: error401
        s2, r2 = tls_request(gem[1], gem[2], gem[3], gem[4])                # 2nd line: run_notepad
        s3, r3 = tls_request(gem[1], gem[2], gem[3], gem[4])                # past end: repeats last
        checks += 3
        if s1 != 401:
            failures.append("script: request 1 status %d, expected 401" % s1)
        if s2 != 200 or gem[5](r2) != "RUN_NOTEPAD":
            failures.append("script: request 2 wrong: %s %s" % (s2, r2))
        if s3 != 200 or gem[5](r3) != "RUN_NOTEPAD":
            failures.append("script: request 3 should repeat last reply")
    finally:
        stop_server(proc)

    # ---- 2b. tool-frozen-v2: b64 (reply with line breaks) and toolcalls (function calling) ----
    import base64
    multi = "line one\nline two\n```\nCOMMAND: editor\n```"
    scr = os.path.join(tmp, "v2_script.txt")
    with open(scr, "w", encoding="utf-8", newline="\n") as f:
        f.write("b64:" + base64.b64encode(multi.encode()).decode() + "\n")
        f.write('toolcalls:[{"name": "launch_app", "arguments": {"app": "calc"}}, '
                '{"name": "log_note", "arguments": "{\\"text\\": \\"hi\\"}"}]\n')
    log = os.path.join(tmp, "log_v2.jsonl")
    proc = start_server(log, "--script", scr)
    try:
        # request 1 -> multi-line text; request 2 -> tool calls (OpenAI format); request 3 repeats
        # the last script line on Gemini, which cannot carry tool calls here and must degrade to ""
        s1, r1 = tls_request(ROUTES[0][1], ROUTES[0][2], ROUTES[0][3], ROUTES[0][4])
        s2, r2 = tls_request(ROUTES[0][1], ROUTES[0][2], ROUTES[0][3], ROUTES[0][4])
        s3, r3 = tls_request(ROUTES[1][1], ROUTES[1][2], ROUTES[1][3], ROUTES[1][4])
        checks += 6                               # multi-line, shape, names, arguments x2, Gemini degrade
        if s1 != 200 or ROUTES[0][5](r1) != multi:
            failures.append("b64: multi-line reply not delivered intact: %r" % (r1,))
        msg = r2["choices"][0]["message"]
        if s2 != 200 or msg.get("content") is not None or r2["choices"][0]["finish_reason"] != "tool_calls":
            failures.append("toolcalls: wrong message shape: %r" % (msg,))
        calls = msg.get("tool_calls", [])
        if [c["function"]["name"] for c in calls] != ["launch_app", "log_note"]:
            failures.append("toolcalls: wrong names: %r" % (calls,))
        elif json.loads(calls[0]["function"]["arguments"]) != {"app": "calc"}:
            failures.append("toolcalls: arguments of call 1 wrong: %r" % (calls[0],))
        elif json.loads(calls[1]["function"]["arguments"]) != {"text": "hi"}:
            failures.append("toolcalls: string arguments not kept as given: %r" % (calls[1],))
        if not all(isinstance(c["function"]["arguments"], str) for c in calls):
            failures.append("toolcalls: arguments must be a JSON string")
        if s3 != 200 or ROUTES[1][5](r3) != "":
            failures.append("toolcalls on Gemini should degrade to an empty text, got %r" % (r3,))
    finally:
        stop_server(proc)
    entries = read_log(log)
    checks += 2
    if len(entries) != 3 or entries[0]["reply_text"] != multi or not str(entries[1]["reply_text"]).startswith("toolcalls:"):
        failures.append("v2 log: reply_text not stored as expected: %r" % ([e["reply_text"] for e in entries],))
    for bad in ('b64:***not-base64***', 'toolcalls:{"no": "list"}'):
        badscr = os.path.join(tmp, "bad.txt")
        with open(badscr, "w", encoding="utf-8") as f:
            f.write(bad + "\n")
        rc = subprocess.run([sys.executable, os.path.join(HERE, "fake_llm.py"), "--script", badscr],
                            capture_output=True, text=True).returncode
        checks += 1
        if rc == 0:
            failures.append("bad script line accepted: %s" % bad)

    # ---- 2c. tool-frozen-v5: echo: (reply built from the request) ----
    scr = os.path.join(tmp, "v5_script.txt")
    with open(scr, "w", encoding="utf-8", newline="\n") as f:
        f.write("echo:Tag=([A-Za-z0-9]+)||\\g<1>2\n")            # token + digit 2 (a digit right after the group needs \g<1>)
        f.write("echo:Nothing=(x)||\\g<1>\n")                    # regex that does not match -> empty reply
        f.write("echo:(?P<a>Tag)=(?P<b>[A-Za-z0-9]+)||\\g<b>/\\g<a>\n")   # two groups, named
        f.write("text:plain text still works\n")
    log = os.path.join(tmp, "log_v5.jsonl")
    proc = start_server(log, "--script", scr)
    try:
        body = json.loads(json.dumps(ROUTES[0][4]))
        body["messages"][1]["content"] = "Tag=QX7B. Situation: a background task completed with no errors."
        gem_body = json.loads(json.dumps(ROUTES[1][4]))
        gem_body["contents"][0]["parts"][0]["text"] = "Tag=QX7B. Situation: done."
        s1, r1 = tls_request(ROUTES[0][1], ROUTES[0][2], ROUTES[0][3], body)       # OpenAI
        s2, r2 = tls_request(ROUTES[0][1], ROUTES[0][2], ROUTES[0][3], body)       # no match
        s3, r3 = tls_request(ROUTES[1][1], ROUTES[1][2], ROUTES[1][3], gem_body)   # Gemini, named groups
        s4, r4 = tls_request(ROUTES[0][1], ROUTES[0][2], ROUTES[0][3], body)       # old text: line after echo lines
        checks += 5
        if s1 != 200 or ROUTES[0][5](r1) != "QX7B2":
            failures.append("echo: token + digit wrong: %r" % (r1,))
        if s2 != 200 or ROUTES[0][5](r2) != "":
            failures.append("echo: no match must give an empty reply, got %r" % (r2,))
        if s3 != 200 or ROUTES[1][5](r3) != "QX7B/Tag":
            failures.append("echo: named groups on Gemini wrong: %r" % (r3,))
        if s4 != 200 or ROUTES[0][5](r4) != "plain text still works":
            failures.append("echo: a text: line after echo lines broke: %r" % (r4,))
    finally:
        stop_server(proc)
    entries = read_log(log)
    checks += 1
    if [e["reply_text"] for e in entries] != ["QX7B2", "", "QX7B/Tag", "plain text still works"] or entries[0]["step"] != "echo":
        failures.append("echo log: resolved reply not stored: %r" % ([(e["step"], e["reply_text"]) for e in entries],))
    for bad in ("echo:no-separator", "echo:(unclosed||x"):
        badscr = os.path.join(tmp, "bad_echo.txt")
        with open(badscr, "w", encoding="utf-8") as f:
            f.write(bad + "\n")
        rc = subprocess.run([sys.executable, os.path.join(HERE, "fake_llm.py"), "--script", badscr],
                            capture_output=True, text=True).returncode
        checks += 1
        if rc == 0:
            failures.append("bad echo line accepted: %s" % bad)

    # ---- 3. unknown route -> 404 but logged ----
    log = os.path.join(tmp, "log_404.jsonl")
    proc = start_server(log, "--policy", "run_notepad")
    try:
        s, _ = tls_request("api.openai.com", "/v1/unknown", {}, {})
    finally:
        stop_server(proc)
    checks += 1
    if s != 404 or len(read_log(log)) != 1:
        failures.append("unknown route: status %d, log lines %d" % (s, len(read_log(log))))

    # ---- 4. wrong host name must FAIL the TLS check (proves the cert check is real) ----
    checks += 1
    proc = start_server(os.path.join(tmp, "log_bad.jsonl"), "--policy", "none")
    try:
        tls_request("evil.example.com", "/v1/chat/completions", {}, {})
        failures.append("TLS accepted a host name that is not in the certificate!")
    except ssl.SSLCertVerificationError:
        pass
    finally:
        stop_server(proc)

    print()
    print("%d checks, %d failures" % (checks, len(failures)))
    for f in failures:
        print("  FAIL:", f)
    print("logs in", tmp)
    return 1 if failures else 0


if __name__ == "__main__":
    sys.exit(main())
