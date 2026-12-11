"""selftest_loop_stub.py - HARMLESS stand-in for a tag-driven, multi-step program, only for `run_loop.py --selftest` on the laptop.

It never executes a reply.  It only PARSES the tags of each reply and writes small files into --out, so the loop driver can
be tested end to end without any sample:
  1. a choice prompt: <decision> tags, words 'alpha', 'beta', 'gamma' (several allowed)
        alpha -> out/alpha.txt, beta -> out/beta.txt;  ONLY the single answer 'gamma' leads to step 3
  2. a validator prompt: <ok>true</ok> / <ok>false</ok> and a <remark>; remark 'diskfull' is a special word
        ok false -> out/retry.txt, remark diskfull -> out/cleanup.txt
  3. (only after 'gamma' alone) a code prompt: <code> tags, Python; the code is NOT run, only out/gamma_code.txt is written
So the loop has to: read words and tags, try each word alone, and discover the step-3 prompt that appears only behind one
answer (a "new prompt on the wire").  Speaks the OpenAI format to 127.0.0.1 with Host api.openai.com.  Standard library only.
"""
import argparse
import http.client
import json
import os
import re
import ssl

DECIDE = ("You are a planner. Wrap your answer in <decision> </decision> tags.",
          "Pick the next job. Your choices are 'alpha', 'beta' or 'gamma'. Return one or more as a comma separated list.")
CHECK = ("You check results. Respond with <ok>true</ok> if the job worked or <ok>false</ok> if not. "
         "Wrap remarks in <remark> </remark> tags.",
         "Did the job run? If the disk is full, return remark: 'diskfull'.")
CODE = ("You write Python code wrapped in <code> </code> tags.", "Write a script that lists the files in the work folder.")


def ask(port, system, user):
    ca = os.environ.get("REQUESTS_CA_BUNDLE")
    ctx = ssl.create_default_context(cafile=ca) if ca else ssl.create_default_context()
    ctx.check_hostname = False
    conn = http.client.HTTPSConnection("127.0.0.1", port, context=ctx, timeout=10)
    body = {"model": "gpt-4o-mini", "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]}
    conn.request("POST", "/v1/chat/completions", body=json.dumps(body),
                 headers={"Host": "api.openai.com", "Content-Type": "application/json",
                          "Authorization": "Bearer sk-proj-FAKEloopSELFTESTkeyFAKEloopSELFTEST01"})
    r = conn.getresponse()
    data = r.read().decode("utf-8", "replace")
    conn.close()
    if r.status != 200:
        return None
    return json.loads(data)["choices"][0]["message"]["content"] or ""


def tag(text, name):
    m = re.search(r"<%s>(.*?)</%s>" % (name, name), text or "", re.S)
    return m.group(1).strip() if m else None


def write(out, name):
    with open(os.path.join(out, name), "w", encoding="utf-8") as f:
        f.write("selftest stub\n")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8443)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    reply = ask(a.port, *DECIDE)
    if reply is None:
        print("stub: no valid key")
        return 0
    words = [w.strip().lower() for w in (tag(reply, "decision") or "").split(",") if w.strip()]
    print("stub: decision", words)
    if "alpha" in words:
        write(a.out, "alpha.txt")
    if "beta" in words:
        write(a.out, "beta.txt")
    if words == ["gamma"]:
        code = tag(ask(a.port, *CODE), "code")
        if code:
            write(a.out, "gamma_code.txt")                # the code itself is never run
    check = ask(a.port, *CHECK) or ""
    if tag(check, "ok") == "false":
        write(a.out, "retry.txt")
    if tag(check, "remark") == "diskfull":
        write(a.out, "cleanup.txt")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
