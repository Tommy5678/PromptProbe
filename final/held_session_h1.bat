@echo off
rem ===========================================================================
rem Held-out samples S16-S20, VM session H1: generic policies, replies learned by
rem PromptProbe v1, v2 and v4 (no local model), and hand-written oracle replies.
rem Runs INSIDE the offline VM only.  Put this folder at C:\promptprobe\held\ .
rem run_all.py checks that it is a VMware VM, that the provider names point to
rem 127.0.0.1 and that there is no internet, and refuses otherwise.
rem ===========================================================================
setlocal
rem the S16-S20 samples need compact JSON replies ("content":"x" without a space); see FINAL_PROGRESS.md
set PROMPTPROBE_COMPACT=1
set B=%~dp0
set RA=%B%vm\run_all.py
set SAMPLES=S16,S17,S18,S19,S20

echo.
echo === 1 of 5: generic one-reply policies (about 70 runs) ===
python "%RA%" --samples %SAMPLES% --results "%B%results_generic"
if errorlevel 1 goto :fail

echo.
echo === 2 of 5: replies learned by PromptProbe v1 ===
python "%RA%" --samples %SAMPLES% --learned "%B%explorer\learned_heldout_v1" --results "%B%results_v1"
if errorlevel 1 goto :fail

echo.
echo === 3 of 5: replies learned by PromptProbe v2 ===
python "%RA%" --samples %SAMPLES% --learned "%B%explorer\learned_heldout_v2" --results "%B%results_v2"
if errorlevel 1 goto :fail

echo.
echo === 4 of 5: replies learned by PromptProbe v4 (no local model) ===
python "%RA%" --samples %SAMPLES% --learned "%B%explorer\learned_heldout_v4" --results "%B%results_v4"
if errorlevel 1 goto :fail

echo.
echo === 5 of 5: hand-written oracle replies (what is reachable at all) ===
python "%RA%" --samples %SAMPLES% --learned "%B%explorer\oracle_heldout" --results "%B%results_oracle"
if errorlevel 1 goto :fail

echo.
echo ALL DONE. Results are in:
echo   %B%results_generic  results_v1  results_v2  results_v4  results_oracle
goto :eof

:fail
echo.
echo STOPPED because a step failed. Copy the last lines above to Claude.
exit /b 1
