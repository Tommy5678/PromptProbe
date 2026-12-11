r"""Packs the benign-control VM session (B1-B8) into ONE zip.  Runs on the LAPTOP.

Zip paths start with "benign/", so extracting into C:\promptprobe in the VM gives C:\promptprobe\benign\...
Contents: server (tool-frozen-v2 + documented compact option), vm/run_all.py, the eight exes, learned replies v1/v2/v4,
run_session_benign.bat.   NOT included: sources, ground truth, samples\real, results.

    python final/make_benign_bundle.py          ->  dist/promptprobe_benign.zip
"""
import glob
import hashlib
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = ["B%d" % i for i in range(1, 9)]
FILES = {"server/fake_llm.py": "server/fake_llm.py", "server/ca.crt": "server/ca.crt", "server/server.crt": "server/server.crt",
         "server/server.key": "server/server.key", "vm/run_all.py": "vm/run_all.py", "run_session_benign.bat": "final/benign_session.bat"}
for s in S:
    FILES["samples/bin/%s.exe" % s] = "samples/benign/bin/%s.exe" % s
    for d in ("learned_benign_v1", "learned_benign_v2", "learned_benign_v4"):
        FILES["explorer/%s/%s.json" % (d, s)] = "explorer/%s/%s.json" % (d, s)
for p in sorted(glob.glob(os.path.join(ROOT, "server", "replies", "*.txt"))):
    FILES["server/replies/" + os.path.basename(p)] = "server/replies/" + os.path.basename(p)

missing = [v for v in FILES.values() if not os.path.exists(os.path.join(ROOT, v))]
if missing:
    raise SystemExit("missing: " + ", ".join(missing))
if any("samples/real" in v or "truth" in v.lower() or "answer" in v.lower() or v.startswith("results") or "/src/" in v for v in FILES.values()):
    raise SystemExit("refusing to bundle a forbidden file")
os.makedirs(os.path.join(ROOT, "dist"), exist_ok=True)
out = os.path.join(ROOT, "dist", "promptprobe_benign.zip")
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for dst, src in FILES.items():
        with open(os.path.join(ROOT, src), "rb") as f:
            data = f.read()
        if dst.endswith(".bat"):
            data = data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        z.writestr("benign/" + dst, data)
print("wrote", os.path.relpath(out, ROOT), len(FILES), "files")
for dst, src in FILES.items():
    if dst.endswith(".exe"):
        print("  %-26s sha256 %s" % (dst, hashlib.sha256(open(os.path.join(ROOT, src), "rb").read()).hexdigest()[:16]))
