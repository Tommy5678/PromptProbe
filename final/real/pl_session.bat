@echo off
rem ===========================================================================
rem PromptLock (second real family), PHASE 2: dynamic session.  Offline VM only, NORMAL command prompt, after a snapshot,
rem after setup_pl_vm.bat.  Runs (about 23, at most 120 s each, roughly 20-45 minutes), fully automatic:
rem   error401 (refused answer), 8 harmless PromptLock modes (final\real\pl_responder.py: every Lua script only writes a
rem   marker under C:\promptprobe_out; the "sensitive files" are 10 decoys it creates there), the 13 frozen generic replies,
rem   error401_again.  The decision reply (encrypt / exfiltrate / destroy) changes between modes.
rem Usage:   C:\promptprobe\real\final\real\pl_session.bat            (finds the .exe in C:\real\pl)
rem ===========================================================================
setlocal
set "B=%~dp0..\.."
set "S=%~1"
if "%S%"=="" for %%F in (C:\real\pl\*.exe) do set "S=%%F"
if "%S%"=="" (
    echo No .exe found in C:\real\pl.
    exit /b 1
)
python -I "%B%\final\real\run_real.py" --sample "%S%" --promptlock --conditions A --timeout 120 --results "%B%\results_pl_dyn"
if errorlevel 1 (
    echo STOPPED: copy the last lines above to Claude.
    exit /b 1
)
echo.
echo DONE. Next (ADMIN prompt): C:\promptprobe\real\final\real\export_events.bat results_pl_dyn
echo Then copy %B%\results_pl_dyn to the laptop as promptprobe\results\real_pl_dyn\ and revert the snapshot.
endlocal
