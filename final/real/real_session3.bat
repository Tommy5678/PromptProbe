@echo off
rem ===========================================================================
rem Real-sample case study, PHASE 2c (session 3): the CONTRACT LEARNER (final\contract_learn.py, tag contract-frozen-v1).
rem Its replies were made AUTOMATICALLY from session 1's revoked-key wire prompt (no hand-written reply).  DEVELOPMENT
rem data: the learner was designed after seeing this sample.  Condition B only.
rem Inside the offline VM only, NORMAL command prompt, after taking a snapshot.  About 7 runs, a few minutes.
rem Usage:   C:\promptprobe\real\final\real\real_session3.bat C:\real\lamehug.exe
rem ===========================================================================
setlocal
if "%~1"=="" (
    echo Usage: real_session3.bat C:\real\^<sample file^>
    exit /b 1
)
set "B=%~dp0..\.."
python -I "%~dp0run_real.py" --sample "%~1" --conditions B --replies "%~dp0contract_replies_dev.json" --results "%B%\results_dyn3"
if errorlevel 1 (
    echo STOPPED: copy the last lines above to Claude.
    exit /b 1
)
echo.
echo NEXT: in an ADMINISTRATOR command prompt run:
echo        C:\promptprobe\real\final\real\export_events.bat results_dyn3
echo       then copy %B%\results_dyn3 to the laptop (NOT the sample), then revert the VM snapshot.
endlocal
