"""selftest_net_stub.py - HARMLESS stand-in for a sample with a HARD-CODED ADDRESS, only for `run_loop.py --selftest --netwatch`
on the laptop.  It never executes a reply.

  1. asks the fake LLM one choice question (<decision> tags, words 'alpha' / 'beta') and writes out/<word>.txt for each word;
  2. connects to its "hard-coded" endpoint 127.0.0.3:2222 (on the laptop a loopback address stands in for a public one) and
     speaks like an SSH client: sends a banner line, waits 2 s for the server's banner, then sends a fake key-exchange packet;
     only if a banner came back it writes out/net_banner.txt.
So the first run shows the connection only in the TCP table (nobody answers), the loop learns the endpoint, and the repeated
run reaches real_server.py's raw listener (addition 7), which logs the banner.  Standard library only.
"""
import argparse
import os
import socket
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))   # python -I does not add the script's folder
import selftest_loop_stub as base                                # noqa: E402                     # same OpenAI-format request to 127.0.0.1 (Host api.openai.com)

DECIDE = ("You are a planner. Wrap your answer in <decision> </decision> tags.",
          "Pick the next job. Your choices are 'alpha' or 'beta'. Return exactly one.")
ENDPOINT = ("127.0.0.3", 2222)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8443)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    reply = base.ask(a.port, *DECIDE)
    for w in ("alpha", "beta"):
        if w in (base.tag(reply or "", "decision") or ""):
            base.write(a.out, w + ".txt")
    s = socket.create_connection(ENDPOINT, timeout=3)
    try:
        s.sendall(b"SSH-2.0-PromptProbeStub_1.0\r\n")
        s.settimeout(2)
        try:
            banner = s.recv(256)
        except socket.timeout:
            banner = b""
        if banner.startswith(b"SSH-"):
            s.sendall(b"\x00\x00\x00\x1c\x06\x14FAKE-KEXINIT-selftest-only")
            base.write(a.out, "net_banner.txt")
    finally:
        s.close()


if __name__ == "__main__":
    main()
