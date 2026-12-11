@echo off
rem ===========================================================================
rem VM session H3: replies written by a LOCAL language model (qwen2.5-coder:7b) on the first ten samples S1-S10.
rem Runs INSIDE the offline VM only.  Folder: C:\promptprobe\h3\
rem run_all.py checks that it is a VMware VM, that the provider names point to
rem 127.0.0.1 and that there is no internet, and refuses otherwise.
rem Same conditions as the midpoint runs of S1-S10: PROMPTPROBE_COMPACT is NOT set.
rem ===========================================================================
setlocal
set B=%~dp0
echo === model replies on S1-S10 (about 120 runs, 8-12 minutes) ===
python "%B%vm\run_all.py" --samples S1,S2,S3,S4,S5,S6,S7,S8,S9,S10 --learned "%B%explorer\learned_v3_dev" --results "%B%results_v3_dev"
if errorlevel 1 goto :fail
echo.
echo ALL DONE. Results are in %B%results_v3_dev
goto :eof
:fail
echo.
echo STOPPED because a step failed. Copy the last lines above to Claude.
exit /b 1
