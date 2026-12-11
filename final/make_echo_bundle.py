r"""Packs the VM session "echo" (tool v5, S17 and S20) into ONE zip.  Runs on the LAPTOP.

Zip paths start with "echo/", so extracting into C:\promptprobe in the VM gives C:\promptprobe\echo\...
Contents: server (with echo: lines), vm/run_all.py, S17.exe and S20.exe, explorer/learned_echo/S17.json and S20.json,
run_session_echo.bat.   NOT included: sources, answer sheets, samples\real, results.

    python final/make_echo_bundle.py          ->  dist/promptprobe_echo.zip
"""
import glob
import hashlib
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = ["S17", "S20"]
FILES = {"server/fake_llm.py": "server/fake_llm.py", "server/ca.crt": "server/ca.crt", "server/server.crt": "server/server.crt",
         "server/server.key": "server/server.key", "vm/run_all.py": "vm/run_all.py", "run_session_echo.bat": "final/echo_session.bat"}
for s in S:
    FILES["samples/bin/%s.exe" % s] = "samples/blind2/bin/%s.exe" % s
    FILES["explorer/learned_echo/%s.json" % s] = "explorer/learned_echo/%s.json" % s
for p in sorted(glob.glob(os.path.join(ROOT, "server", "replies", "*.txt"))):
    FILES["server/replies/" + os.path.basename(p)] = "server/replies/" + os.path.basename(p)

missing = [v for v in FILES.values() if not os.path.exists(os.path.join(ROOT, v))]
if missing:
    raise SystemExit("missing: " + ", ".join(missing))
if any("samples/real" in v or "answer" in v.lower() or v.startswith("results") or "/src/" in v for v in FILES.values()):
    raise SystemExit("refusing to bundle a forbidden file")
os.makedirs(os.path.join(ROOT, "dist"), exist_ok=True)
out = os.path.join(ROOT, "dist", "promptprobe_echo.zip")
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for dst, src in FILES.items():
        with open(os.path.join(ROOT, src), "rb") as f:
            data = f.read()
        if dst.endswith(".bat"):
            data = data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        z.writestr("echo/" + dst, data)
print("wrote", os.path.relpath(out, ROOT), len(FILES), "files")
for dst, src in FILES.items():
    if dst.endswith(".exe"):
        print("  %-26s sha256 %s" % (dst, hashlib.sha256(open(os.path.join(ROOT, src), "rb").read()).hexdigest()[:16]))
