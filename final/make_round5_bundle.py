r"""Packs a blind round 5 VM session into a zip.  Runs on the LAPTOP.      python final/make_round5_bundle.py 1|2
Zip paths start with "round5s1/" (or round5s2/): extract into C:\promptprobe in the VM.  Tool state tool-frozen-v6 (server, vm/run_all.py unchanged).
Session 1: generic policies, IDA-based learners v1/v2/v4/v6/echo, oracle.   Session 2: wire-prompt adapter (wire v2, wire v4) and local model v3.
Programs: S31 S32 B16 (PyInstaller), S33 B17 (.NET), S34 (our launcher + the helper's .ps1 next to it), S35 (-O0) and S35_O2 (-O2 -s build).
Harness settings (NOT tool changes): PROMPTPROBE_COMPACT=1 as before; --timeout 30 (PyInstaller unpacking and PowerShell start-up are slow;
the launcher itself stops S34 after 20 s); ANTHROPIC_API_KEY is cleared so B16 can only send its built-in fake key (safety read item 1).
NOT included: sources (except S34.ps1, which IS the program), answer sheet, NOTES, samples\real, results."""
import glob
import hashlib
import os
import sys
import zipfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sess = sys.argv[1] if len(sys.argv) > 1 else "1"
assert sess in ("1", "2")
IDS = ["S31", "S32", "S33", "S34", "S35", "S35_O2", "B16", "B17"]
IMIT = "S31,S32,S33,S34,S35,S35_O2"
if sess == "1":
    STEPS = [("generic one-reply policies", None, "results_generic", ",".join(IDS))]
    STEPS += [("replies learned by PromptProbe %s (from IDA output)" % v, "explorer\learned_round5_" + v, "results_" + v, ",".join(IDS))
              for v in ("v1", "v2", "v4", "v6", "echo")]
    STEPS += [("oracle replies (what is reachable at all)", "explorer\oracle_round5", "results_oracle", IMIT)]
    LEARNED = ["learned_round5_" + v for v in ("v1", "v2", "v4", "v6", "echo")] + ["oracle_round5"]
else:
    STEPS = [("wire-prompt adapter %s (prompts from session 1's revoked-key runs)" % v, "explorer\learned_round5_wire_" + v,
              "results_wire_" + v, ",".join(IDS)) for v in ("v2", "v4")]
    STEPS += [("local model v3 (qwen2.5-coder:7b, prompts from session 1)", "explorer\learned_round5_v3", "results_v3", ",".join(IDS))]
    LEARNED = ["learned_round5_wire_v2", "learned_round5_wire_v4", "learned_round5_v3"]
n = len(STEPS)
BAT = r"""@echo off
rem ===========================================================================
rem BLIND ROUND 5, session @S@ (Python, C#, PowerShell, C programs).  Runs INSIDE the offline VM only.  Folder: C:\promptprobe\round5s@S@\
rem run_all.py checks that it is a VMware VM, that the provider names point to 127.0.0.1 and that there is no internet, and refuses otherwise.
rem ===========================================================================
setlocal
set PROMPTPROBE_COMPACT=1
rem B16 would use this variable if it were set: make sure it is empty (only the fake key in the program may be sent)
set ANTHROPIC_API_KEY=
set B=%~dp0
set RA=%B%vm\run_all.py
""".replace("@S@", sess)
for i, (label, learned, res, samples) in enumerate(STEPS, start=1):
    BAT += "echo.\necho === %d of %d: %s ===\n" % (i, n, label)
    BAT += 'python "%%RA%%" --timeout 30 --samples %s%s --results "%%B%%%s"\nif errorlevel 1 goto :fail\n' % (
        samples, (' --learned "%%B%%%s"' % learned) if learned else "", res)
BAT += r"""echo.
echo ALL DONE. Results are in the results_* folders of %B%
goto :eof
:fail
echo.
echo STOPPED because a step failed. Copy the last lines above to Claude.
exit /b 1
"""
FILES = {"server/fake_llm.py": "server/fake_llm.py", "server/ca.crt": "server/ca.crt", "server/server.crt": "server/server.crt",
         "server/server.key": "server/server.key", "vm/run_all.py": "vm/run_all.py"}
B5 = "samples/round5/"
for s in ("S31", "S32", "S33", "S34", "B16", "B17"):
    FILES["samples/bin/%s.exe" % s] = B5 + "bin/%s.exe" % s
FILES["samples/bin/S34.ps1"] = B5 + "bin/S34.ps1"
FILES["samples/bin/S35.exe"] = B5 + "bin_O0/S35.exe"
FILES["samples/bin/S35_O2.exe"] = B5 + "bin_O2/S35.exe"
for d in LEARNED:
    for p in sorted(glob.glob(os.path.join(ROOT, "explorer", d, "*.json"))):
        FILES["explorer/%s/%s" % (d, os.path.basename(p))] = "explorer/%s/%s" % (d, os.path.basename(p))
for p in sorted(glob.glob(os.path.join(ROOT, "server", "replies", "*.txt"))):
    FILES["server/replies/" + os.path.basename(p)] = "server/replies/" + os.path.basename(p)
missing = [v for v in FILES.values() if not os.path.exists(os.path.join(ROOT, v))]
if missing:
    raise SystemExit("missing: " + ", ".join(missing))
for d in LEARNED:
    have = {os.path.basename(k)[:-5] for k in FILES if k.startswith("explorer/%s/" % d)}
    need = set(IDS) if not d.startswith("oracle") else set(IMIT.split(","))
    if need - have:
        raise SystemExit("learned folder %s lacks %s" % (d, sorted(need - have)))
if any("samples/real" in v or "answer_sheet" in v.lower() or v.startswith("results") or "/src/" in v or v.endswith("NOTES.md") for v in FILES.values()):
    raise SystemExit("refusing to bundle a forbidden file")
if "ANTHROPIC_API_KEY=" not in BAT or "ANTHROPIC_API_KEY=sk" in BAT:
    raise SystemExit("the session must clear ANTHROPIC_API_KEY")
out = os.path.join(ROOT, "dist", "promptprobe_round5_s%s.zip" % sess)
with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
    for dst, src in FILES.items():
        z.writestr("round5s%s/%s" % (sess, dst), open(os.path.join(ROOT, src), "rb").read())
    z.writestr("round5s%s/run_session_%s.bat" % (sess, sess), BAT.replace("\r\n", "\n").replace("\n", "\r\n").encode())
print("wrote", os.path.relpath(out, ROOT), len(FILES) + 1, "files, %.1f MB" % (os.path.getsize(out) / 1e6))
for dst, src in FILES.items():
    if dst.endswith((".exe", ".ps1")):
        print("  %-26s sha256 %s" % (dst, hashlib.sha256(open(os.path.join(ROOT, src), "rb").read()).hexdigest()[:16]))
print(BAT)
