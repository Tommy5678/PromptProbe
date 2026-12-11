@echo off
rem ===========================================================================
rem Blind samples S11-S15, VM session 1 (generic + hand-written + v1 + v2 replies).
rem Runs INSIDE the offline VM only.  Put this folder at C:\promptprobe\blind\ .
rem Each run_all.py call checks that it is a VMware VM, that the provider names
rem point to 127.0.0.1 and that there is no internet, and refuses otherwise.
rem ===========================================================================
setlocal
set B=%~dp0
set RA=%B%vm\run_all.py
set SAMPLES=S11,S12,S13,S14,S15

echo.
echo === 1 of 3: generic replies + hand-written replies (about 80 runs) ===
python "%RA%" --samples %SAMPLES% --results "%B%results_generic"
if errorlevel 1 goto :fail

echo.
echo === 2 of 3: replies learned by PromptProbe v1 (about 45 runs) ===
python "%RA%" --samples %SAMPLES% --learned "%B%explorer\learned_blind_v1" --results "%B%results_v1"
if errorlevel 1 goto :fail

echo.
echo === 3 of 3: replies learned by PromptProbe v2 (about 45 runs) ===
python "%RA%" --samples %SAMPLES% --learned "%B%explorer\learned_blind_v2" --results "%B%results_v2"
if errorlevel 1 goto :fail

echo.
echo ALL DONE. Results are in:
echo   %B%results_generic
echo   %B%results_v1
echo   %B%results_v2
goto :eof

:fail
echo.
echo STOPPED because a step failed. Copy the last lines above to Claude.
exit /b 1
