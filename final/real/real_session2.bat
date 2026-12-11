@echo off
rem ===========================================================================
rem Real-sample case study, PHASE 2b (session 2): replies that do what the sample's prompt asks, harmlessly
rem (create C:\Programdata\info\info.txt with a marker line), so the sample passes its stage gate and reaches
rem its second prompt and its upload.  Condition B only (condition A was refused on TLS in session 1).
rem Inside the offline VM only, NORMAL command prompt, after taking a snapshot.  About 8 runs, a few minutes.
rem Usage:   C:\promptprobe\real\final\real\real_session2.bat C:\real\lamehug.exe
rem ===========================================================================
setlocal
if "%~1"=="" (
    echo Usage: real_session2.bat C:\real\^<sample file^>
    exit /b 1
)
set "B=%~dp0..\.."
python -I "%~dp0run_real.py" --sample "%~1" --conditions B --replies "%~dp0session2_replies.json" --results "%B%\results_dyn2"
if errorlevel 1 (
    echo STOPPED: copy the last lines above to Claude.
    exit /b 1
)
echo.
echo NEXT: in an ADMINISTRATOR command prompt run:
echo        C:\promptprobe\real\final\real\export_events.bat results_dyn2
echo       then copy %B%\results_dyn2 to the laptop (NOT the sample), then revert the VM snapshot.
endlocal
