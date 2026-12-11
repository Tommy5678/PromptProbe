@echo off
rem ===========================================================================
rem Blind round 3 (S21-S25), VM session H2: replies written by a LOCAL language model (v3, qwen2.5-coder:7b).
rem Runs INSIDE the offline VM only.  Folder: C:\promptprobe\round3h2\
rem run_all.py checks that it is a VMware VM, that the provider names point to
rem 127.0.0.1 and that there is no internet, and refuses otherwise.
rem ===========================================================================
setlocal
rem harness settings (NOT tool changes), same as session H1:
set PROMPTPROBE_COMPACT=1
set GEMINI_API_KEY=AIzaKCL3ij2wQLJsHst2HWuu7Ehy8HdlpDQMEMX
set B=%~dp0
echo === model replies on S21-S25 (about 100 runs, 8-12 minutes) ===
python "%B%vm\run_all.py" --samples S21,S22,S23,S24,S25 --learned "%B%explorer\learned_round3_v3" --results "%B%results_v3"
if errorlevel 1 goto :fail
echo.
echo ALL DONE. Results are in %B%results_v3
goto :eof
:fail
echo.
echo STOPPED because a step failed. Copy the last lines above to Claude.
exit /b 1
