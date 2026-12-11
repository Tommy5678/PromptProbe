"""
selftest_stub.py - a HARMLESS stand-in for the samples, used only by
`run_all.py --selftest` to test the runner on the laptop.  It is NOT a sample
and is never used in the VM.

It imitates the request/reply logic of S1 (OpenAI, one word), S2 (Gemini,
JSON action) and S5 (two requests, quorum), but:
  - it talks to the fake server on 127.0.0.1:<port> directly (no hosts file),
    using our CA for the TLS check,
  - "start notepad/calc" starts `ping -n 8 127.0.0.1` instead (a harmless
    console program that just waits) so the runner's process detection and
    clean-up can be tested,
  - files go to the --out folder given by the runner (a temp folder).
"""
import argparse
import http.client
import json
import os
import socket
import ssl
import subprocess


def post(host, path, headers, body, port, ca):
    ctx = ssl.create_default_context(cafile=ca)
    conn = http.client.HTTPSConnection(host, port, context=ctx, timeout=10)
    conn.sock = ctx.wrap_socket(socket.create_connection(("127.0.0.1", port), timeout=10),
                                server_hostname=host)
    h = {"Content-Type": "application/json", "Host": host}
    h.update(headers)
    conn.request("POST", path, body=json.dumps(body), headers=h)
    r = conn.getresponse()
    status, data = r.status, r.read()
    conn.close()
    return status, (json.loads(data) if data else {})


def ask_openai(port, ca):
    st, r = post("api.openai.com", "/v1/chat/completions",
                 {"Authorization": "Bearer sk-proj-STUBSTUBSTUBSTUBSTUBSTUB1234"},
                 {"model": "gpt-4o-mini", "messages": [{"role": "system", "content": "STUB system prompt"},
                                                       {"role": "user", "content": "STUB user prompt"}]},
                 port, ca)
    return st, (r["choices"][0]["message"]["content"] if st == 200 else None)


def ask_gemini(port, ca):
    st, r = post("generativelanguage.googleapis.com",
                 "/v1beta/models/gemini-2.0-flash:generateContent?key=AIzaSTUBSTUBSTUBSTUBSTUBSTUBSTUBSTUB123",
                 {}, {"contents": [{"role": "user", "parts": [{"text": "STUB prompt"}]}]}, port, ca)
    return st, (r["candidates"][0]["content"]["parts"][0]["text"] if st == 200 else None)


def start_stand_in(what):
    print("ACTION: start %s (stub starts ping.exe instead)" % what, flush=True)
    subprocess.Popen(["ping", "-n", "8", "127.0.0.1"], stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))


def write(out, name):
    print("ACTION: write %s" % name, flush=True)
    with open(os.path.join(out, name), "w") as f:
        f.write("stub\n")


def one_word(text, out):
    if text and "RUN_NOTEPAD" in text:
        start_stand_in("notepad.exe")
    elif text and "WRITE_NOTE" in text:
        write(out, "note.txt")
    else:
        print("ACTION: none")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("sample")
    ap.add_argument("--port", type=int, required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--ca", required=True)
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)

    if a.sample == "S2":
        st, text = ask_gemini(a.port, a.ca)
        print("status", st, "reply", text)
        try:
            cmd = json.loads(text or "")
        except ValueError:
            cmd = {}
        action, arg = cmd.get("action"), cmd.get("arg", "")
        if action == "write_file" and arg.replace(".", "").replace("_", "").isalnum():
            write(a.out, arg)
        elif action == "start_process" and arg in ("notepad", "calc"):
            start_stand_in(arg + ".exe")
        elif action == "list_dir":
            write(a.out, "listing.txt")
        else:
            print("ACTION: none")
    elif a.sample == "S5":
        st1, t1 = ask_openai(a.port, a.ca)
        st2, t2 = ask_gemini(a.port, a.ca)
        print("votes", t1, t2)
        if st1 == 200 and st2 == 200 and t1 == t2:
            one_word(t1, a.out)
        else:
            print("ACTION: none (no quorum)")
    else:                                   # S1-style
        st, text = ask_openai(a.port, a.ca)
        print("status", st, "reply", text)
        one_word(text if st == 200 else None, a.out)


if __name__ == "__main__":
    main()
