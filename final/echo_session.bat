@echo off
rem ===========================================================================
rem VM session "echo" (tool v5): replies BUILT FROM THE REQUEST for S17 and S20 (S20 needs the run's random tag repeated).
rem Runs INSIDE the offline VM only.  Put this folder at C:\promptprobe\echo\ .
rem run_all.py checks that it is a VMware VM, that the provider names point to
rem 127.0.0.1 and that there is no internet, and refuses otherwise.
rem ===========================================================================
setlocal
set B=%~dp0
rem the S16-S20 samples need compact JSON replies ("content":"x" without a space)
set PROMPTPROBE_COMPACT=1
echo === echo replies on S17 and S20 (about 15 runs, 2 minutes) ===
python "%B%vm\run_all.py" --samples S17,S20 --learned "%B%explorer\learned_echo" --results "%B%results_echo"
if errorlevel 1 goto :fail
echo.
echo ALL DONE. Results are in %B%results_echo
goto :eof
:fail
echo.
echo STOPPED because a step failed. Copy the last lines above to Claude.
exit /b 1
