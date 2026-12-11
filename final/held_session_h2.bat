@echo off
rem ===========================================================================
rem Held-out samples S16-S20, VM session H2: replies written by a LOCAL language model (v3).
rem Runs INSIDE the offline VM only.  Folder: C:\promptprobe\held2\
rem run_all.py checks that it is a VMware VM, that the provider names point to
rem 127.0.0.1 and that there is no internet, and refuses otherwise.
rem ===========================================================================
setlocal
set B=%~dp0
rem the S16-S20 samples need compact JSON replies ("content":"x" without a space); see FINAL_PROGRESS.md
set PROMPTPROBE_COMPACT=1
echo === model replies on S16-S20 (about 130 runs, 10-15 minutes) ===
python "%B%vm\run_all.py" --samples S16,S17,S18,S19,S20 --learned "%B%explorer\learned_heldout_v3" --results "%B%results_v3"
if errorlevel 1 goto :fail
echo.
echo ALL DONE. Results are in %B%results_v3
goto :eof
:fail
echo.
echo STOPPED because a step failed. Copy the last lines above to Claude.
exit /b 1
