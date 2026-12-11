@echo off
rem ===========================================================================
rem Blind samples, VM session 2: replies written by a local language model (v3)
rem on S11, S12, S13.  Runs INSIDE the offline VM only.  Folder: C:\promptprobe\blind2\
rem run_all.py checks that it is a VMware VM, that the provider names point to
rem 127.0.0.1 and that there is no internet, and refuses otherwise.
rem ===========================================================================
setlocal
set B=%~dp0
echo === v3 replies on S11, S12, S13 (about 90 runs, 8-10 minutes) ===
python "%B%vm\run_all.py" --samples S11,S12,S13 --learned "%B%explorer\learned_blind_v3" --results "%B%results_v3"
if errorlevel 1 goto :fail
echo.
echo ALL DONE. Results are in %B%results_v3
goto :eof
:fail
echo.
echo STOPPED because a step failed. Copy the last lines above to Claude.
exit /b 1
