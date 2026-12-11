@echo off
rem ===========================================================================
rem Real-sample case study, PHASE 2: run the sample under fake-LLM replies.  Inside the offline VM only,
rem from a NORMAL (not administrator) command prompt, AFTER taking a VM snapshot.
rem Usage:   C:\promptprobe\real\final\real\real_session.bat C:\real\lamehug.exe
rem run_real.py refuses to start unless: VMware VM, provider and hub names -> 127.0.0.1, no internet,
rem not elevated, and the file's SHA-256 is one of the three published LameHug hashes.
rem Takes up to about 60 minutes (about 40 runs, 90 s at most each).
rem ===========================================================================
setlocal
if "%~1"=="" (
    echo Usage: real_session.bat C:\real\^<sample file^>
    exit /b 1
)
set "B=%~dp0..\.."
python -I "%~dp0run_real.py" --sample "%~1" --results "%B%\results_dyn"
if errorlevel 1 (
    echo STOPPED: copy the last lines above to Claude.
    exit /b 1
)
echo.
echo NEXT: right-click export_events.bat -^> "Run as administrator" (saves the command lines), then copy
echo       %B%\results_dyn to the laptop (NOT the sample), then revert the VM snapshot.
endlocal
