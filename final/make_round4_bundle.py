r"""Packs the blind round 4 VM session (S26-S30, B13-B15) for ONE build into a zip.  Runs on the LAPTOP.   python final/make_round4_bundle.py o2|o0
Zip paths start with "round4o2/" (or round4o0/): extract into C:\promptprobe in the VM.  Tool state tool-frozen-v6 (server, vm/run_all.py unchanged).
Contents: server files, vm/run_all.py, the eight exes of that build, learned replies v1/v2/v4/v6/echo (from the static output of THAT build), oracle
replies (S26-S30), a generated session .bat.  NOT included: sources, answer sheet, NOTES, samples\real, results."""
import glob
import hashlib
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
b = sys.argv[1] if len(sys.argv) > 1 else "o2"
assert b in ("o0", "o2")
S = ["S26", "S27", "S28", "S29", "S30", "B13", "B14", "B15"]
BIN = "samples/round4/bin_%s" % b.upper()
BAT = r"""@echo off
rem ===========================================================================
rem BLIND ROUND 4, build @BU@: generic policies, replies learned from the @BU@ static output by PromptProbe v1, v2, v4, v6 and the echo
rem learner (no local model), and oracle replies (S26-S30).  Runs INSIDE the offline VM only.  Folder: C:\promptprobe\round4@b@\
rem run_all.py checks that it is a VMware VM, that the provider names point to 127.0.0.1 and that there is no internet, and refuses otherwise.
rem ===========================================================================
setlocal
rem harness setting (NOT a tool change): the programs search for "content":"x" without a space -> compact JSON replies
set PROMPTPROBE_COMPACT=1
set B=%~dp0
set RA=%B%vm\run_all.py
set SAMPLES=S26,S27,S28,S29,S30,B13,B14,B15
echo.
echo === 1 of 7: generic one-reply policies ===
python "%RA%" --samples %SAMPLES% --results "%B%results_generic"
if errorlevel 1 goto :fail
"""
STEP = r"""echo.
echo === @N@ of 7: replies learned by PromptProbe @V@ ===
python "%RA%" --samples %SAMPLES% --learned "%B%explorer\learned_round4_@b@_@V@" --results "%B%results_@V@"
if errorlevel 1 goto :fail
"""
for i, v in enumerate(("v1", "v2", "v4", "v6", "echo"), start=2):
    BAT += STEP.replace("@N@", str(i)).replace("@V@", v)
BAT += r"""echo.
echo === 7 of 7: oracle replies (what is reachable at all), S26-S30 ===
python "%RA%" --samples S26,S27,S28,S29,S30 --learned "%B%explorer\oracle_round4" --results "%B%results_oracle"
if errorlevel 1 goto :fail
echo.
echo ALL DONE. Results are in:
echo   %B%results_generic  results_v1  results_v2  results_v4  results_v6  results_echo  results_oracle
goto :eof
:fail
echo.
echo STOPPED because a step failed. Copy the last lines above to Claude.
exit /b 1
"""
BAT = BAT.replace("@BU@", b.upper()).replace("@b@", b)
FILES = {"server/fake_llm.py": "server/fake_llm.py", "server/ca.crt": "server/ca.crt", "server/server.crt": "server/server.crt",
         "server/server.key": "server/server.key", "vm/run_all.py": "vm/run_all.py"}
for s in S:
    FILES["samples/bin/%s.exe" % s] = "%s/%s.exe" % (BIN, s)
    for d in ("v1", "v2", "v4", "v6", "echo"):
        FILES["explorer/learned_round4_%s_%s/%s.json" % (b, d, s)] = "explorer/learned_round4_%s_%s/%s.json" % (b, d, s)
    if s.startswith("S"):
        FILES["explorer/oracle_round4/%s.json" % s] = "explorer/oracle_round4/%s.json" % s
for p in sorted(glob.glob(os.path.join(ROOT, "server", "replies", "*.txt"))):
    FILES["server/replies/" + os.path.basename(p)] = "server/replies/" + os.path.basename(p)
missing = [v for v in FILES.values() if not os.path.exists(os.path.join(ROOT, v))]
if missing:
    raise SystemExit("missing: " + ", ".join(missing))
if any("samples/real" in v or "answer_sheet" in v.lower() or v.startswith("results") or "/src/" in v or v.endswith("NOTES.md") for v in FILES.values()):
    raise SystemExit("refusing to bundle a forbidden file")
os.makedirs(os.path.join(ROOT, "dist"), exist_ok=True)
out = os.path.join(ROOT, "dist", "promptprobe_round4_%s.zip" % b)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for dst, src in FILES.items():
        z.writestr("round4%s/%s" % (b, dst), open(os.path.join(ROOT, src), "rb").read())
    z.writestr("round4%s/run_session_%s.bat" % (b, b), BAT.replace("\r\n", "\n").replace("\n", "\r\n").encode())
print("wrote", os.path.relpath(out, ROOT), len(FILES) + 1, "files")
for dst, src in FILES.items():
    if dst.endswith(".exe"):
        print("  %-26s sha256 %s" % (dst, hashlib.sha256(open(os.path.join(ROOT, src), "rb").read()).hexdigest()[:16]))
