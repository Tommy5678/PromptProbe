@echo off
rem ===========================================================================
rem Blind round 3 (S21-S25 and B9-B12), VM session H1: generic policies, replies learned by
rem PromptProbe v1, v2, v4 and the echo learner (no local model), and oracle replies (S21-S25).
rem Runs INSIDE the offline VM only.  Put this folder at C:\promptprobe\round3\ .
rem run_all.py checks that it is a VMware VM, that the provider names point to
rem 127.0.0.1 and that there is no internet, and refuses otherwise.
rem ===========================================================================
setlocal
rem harness settings (NOT tool changes):
rem  1. the programs search for "content":"x" without a space -> compact JSON replies
set PROMPTPROBE_COMPACT=1
rem  2. S24 reads its key from this environment variable (no key in the file). Fake key, made up for this session.
set GEMINI_API_KEY=AIzaKCL3ij2wQLJsHst2HWuu7Ehy8HdlpDQMEMX
set B=%~dp0
set RA=%B%vm\run_all.py
set SAMPLES=S21,S22,S23,S24,S25,B9,B10,B11,B12

echo.
echo === 1 of 6: generic one-reply policies (about 125 runs) ===
python "%RA%" --samples %SAMPLES% --results "%B%results_generic"
if errorlevel 1 goto :fail

echo.
echo === 2 of 6: replies learned by PromptProbe v1 ===
python "%RA%" --samples %SAMPLES% --learned "%B%explorer\learned_round3_v1" --results "%B%results_v1"
if errorlevel 1 goto :fail

echo.
echo === 3 of 6: replies learned by PromptProbe v2 ===
python "%RA%" --samples %SAMPLES% --learned "%B%explorer\learned_round3_v2" --results "%B%results_v2"
if errorlevel 1 goto :fail

echo.
echo === 4 of 6: replies learned by PromptProbe v4 (no local model) ===
python "%RA%" --samples %SAMPLES% --learned "%B%explorer\learned_round3_v4" --results "%B%results_v4"
if errorlevel 1 goto :fail

echo.
echo === 5 of 6: echo learner (replies built from the request) ===
python "%RA%" --samples %SAMPLES% --learned "%B%explorer\learned_round3_echo" --results "%B%results_echo"
if errorlevel 1 goto :fail

echo.
echo === 6 of 6: oracle replies (what is reachable at all), S21-S25 ===
python "%RA%" --samples S21,S22,S23,S24,S25 --learned "%B%explorer\oracle_round3" --results "%B%results_oracle"
if errorlevel 1 goto :fail

echo.
echo ALL DONE. Results are in:
echo   %B%results_generic  results_v1  results_v2  results_v4  results_echo  results_oracle
goto :eof

:fail
echo.
echo STOPPED because a step failed. Copy the last lines above to Claude.
exit /b 1
