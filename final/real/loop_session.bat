@echo off
rem ===========================================================================
rem CLOSED LOOP on the three real samples (tag loop-frozen-v1; DEVELOPMENT data: all three were seen before).
rem Offline VM only, NORMAL command prompt, after taking a snapshot, after setup_real_vm.bat AND setup_pl_vm.bat (admin).
rem One command per sample, no human step in between: final\real\run_loop.py runs error401, then the loop (every new
rem prompt is answered at once by final\loop_learn.py; one changed answer per run) until nothing is left, then error401_again.
rem   PromptLock      condition A (Go uses the Windows store), listeners on its hard-coded IP   -> results_loop_pl
rem   LameHug 766c    condition B (certifi needs the CA variables)                              -> results_loop_lh
rem   LameHug d6af    condition B; its runs end by the 90 s timeout (it waits on SFTP)          -> results_loop_ho
rem Roughly 5 + 5 + 30 minutes.  Give "-" for a sample you want to skip.
rem Usage:   C:\promptprobe\real\final\real\loop_session.bat C:\real\pl\<file>.exe C:\real\<766c file> C:\real\<d6af file>
rem ===========================================================================
setlocal
if "%~3"=="" (
    echo Usage: loop_session.bat ^<PromptLock exe^> ^<LameHug 766c^> ^<LameHug d6af^>    ^(use - to skip one^)
    exit /b 1
)
set "B=%~dp0..\.."
if not "%~1"=="-" (
    echo === 1 of 3: PromptLock ===
    python -I "%~dp0run_loop.py" --sample "%~1" --promptlock-net --condition A --timeout 120 --results "%B%\results_loop_pl"
    if errorlevel 1 goto :fail
)
if not "%~2"=="-" (
    echo === 2 of 3: LameHug 766c ===
    python -I "%~dp0run_loop.py" --sample "%~2" --condition B --timeout 90 --results "%B%\results_loop_lh"
    if errorlevel 1 goto :fail
)
if not "%~3"=="-" (
    echo === 3 of 3: LameHug d6af ===
    python -I "%~dp0run_loop.py" --sample "%~3" --condition B --timeout 90 --results "%B%\results_loop_ho"
    if errorlevel 1 goto :fail
)
echo.
echo DONE.  In an ADMINISTRATOR prompt run, for each folder that was made:
echo    C:\promptprobe\real\final\real\export_events.bat results_loop_pl   (and results_loop_lh, results_loop_ho)
echo Then copy the results_loop_* folders to the laptop (NOT the samples) and revert the snapshot.
goto :eof
:fail
echo STOPPED: copy the last lines above to Claude.
exit /b 1
