@echo off
rem ===========================================================================
rem Benign control set B1-B8, VM session: the 14 generic one-reply policies and the replies learned by
rem PromptProbe v1, v2 and v4 (words found in the binaries).  Same harness as the earlier sessions.
rem Runs INSIDE the offline VM only.  Put this folder at C:\promptprobe\benign\ .
rem run_all.py checks that it is a VMware VM, that the provider names point to
rem 127.0.0.1 and that there is no internet, and refuses otherwise.
rem ===========================================================================
setlocal
set B=%~dp0
set RA=%B%vm\run_all.py
set SAMPLES=B1,B2,B3,B4,B5,B6,B7,B8

echo.
echo === 1 of 4: generic one-reply policies (about 120 runs) ===
python "%RA%" --samples %SAMPLES% --results "%B%results_generic"
if errorlevel 1 goto :fail

echo.
echo === 2 of 4: replies learned by PromptProbe v1 ===
python "%RA%" --samples %SAMPLES% --learned "%B%explorer\learned_benign_v1" --results "%B%results_v1"
if errorlevel 1 goto :fail

echo.
echo === 3 of 4: replies learned by PromptProbe v2 ===
python "%RA%" --samples %SAMPLES% --learned "%B%explorer\learned_benign_v2" --results "%B%results_v2"
if errorlevel 1 goto :fail

echo.
echo === 4 of 4: replies learned by PromptProbe v4 ===
python "%RA%" --samples %SAMPLES% --learned "%B%explorer\learned_benign_v4" --results "%B%results_v4"
if errorlevel 1 goto :fail

echo.
echo ALL DONE. Results are in:
echo   %B%results_generic  results_v1  results_v2  results_v4
goto :eof

:fail
echo.
echo STOPPED because a step failed. Copy the last lines above to Claude.
exit /b 1
