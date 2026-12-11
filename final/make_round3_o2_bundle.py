r"""Packs the ABLATION VM session O2 (round 3 programs rebuilt -O2 -s) into ONE zip.  Runs on the LAPTOP.

Zip paths start with "round3o2/", so extracting into C:\promptprobe in the VM gives C:\promptprobe\round3\...
Contents: server (tool-frozen-v5), vm/run_all.py, the nine exes, learned replies v1/v2/v4/echo, oracle replies, session .bat.
NOT included: sources, answer sheet, NOTES, samples\real, results.

    python final/make_round3_bundle.py          ->  dist/promptprobe_round3_o2.zip
"""
import glob
import hashlib
import os
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
S = ["S21", "S22", "S23", "S24", "S25", "B9", "B10", "B11", "B12"]
FILES = {"server/fake_llm.py": "server/fake_llm.py", "server/ca.crt": "server/ca.crt", "server/server.crt": "server/server.crt",
         "server/server.key": "server/server.key", "vm/run_all.py": "vm/run_all.py", "run_session_o2.bat": "final/round3_o2_session.bat"}
for s in S:
    FILES["samples/bin/%s.exe" % s] = "samples/round3/bin_O2/%s.exe" % s
    for d in ("learned_round3_o2_v1", "learned_round3_o2_v2", "learned_round3_o2_v4", "learned_round3_o2_v6", "learned_round3_o2_echo"):
        FILES["explorer/%s/%s.json" % (d, s)] = "explorer/%s/%s.json" % (d, s)
    if s.startswith("S"):
        FILES["explorer/oracle_round3/%s.json" % s] = "explorer/oracle_round3/%s.json" % s
for p in sorted(glob.glob(os.path.join(ROOT, "server", "replies", "*.txt"))):
    FILES["server/replies/" + os.path.basename(p)] = "server/replies/" + os.path.basename(p)

missing = [v for v in FILES.values() if not os.path.exists(os.path.join(ROOT, v))]
if missing:
    raise SystemExit("missing: " + ", ".join(missing))
if any("samples/real" in v or "answer_sheet" in v.lower() or v.startswith("results") or "/src/" in v or v.endswith("NOTES.md") for v in FILES.values()):
    raise SystemExit("refusing to bundle a forbidden file")
os.makedirs(os.path.join(ROOT, "dist"), exist_ok=True)
out = os.path.join(ROOT, "dist", "promptprobe_round3_o2.zip")
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for dst, src in FILES.items():
        with open(os.path.join(ROOT, src), "rb") as f:
            data = f.read()
        if dst.endswith(".bat"):
            data = data.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        z.writestr("round3o2/" + dst, data)
print("wrote", os.path.relpath(out, ROOT), len(FILES), "files")
for dst, src in FILES.items():
    if dst.endswith(".exe"):
        print("  %-26s sha256 %s" % (dst, hashlib.sha256(open(os.path.join(ROOT, src), "rb").read()).hexdigest()[:16]))
