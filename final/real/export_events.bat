@echo off
rem ===========================================================================
rem Real-sample case study: saves Windows "process created" events (4688, with command lines) next to the
rem results, so the laptop scorer can see the exact commands the sample ran.  VM only, Run as administrator
rem (only administrators may read the Security log).  Reads the log; changes nothing.
rem ===========================================================================
setlocal
net session >nul 2>&1
if errorlevel 1 (
    echo ERROR: right-click this file and choose "Run as administrator".
    pause
    exit /b 1
)
rem optional argument: the results folder name (default results_dyn), e.g.  export_events.bat results_dyn2
set "SESSION=%~1"
if "%SESSION%"=="" set "SESSION=results_dyn"
set "R=%~dp0..\..\%SESSION%"
if not exist "%R%\session.json" (
    echo ERROR: %R%\session.json not found - run real_session.bat first.
    pause
    exit /b 1
)
wevtutil qe Security /q:"*[System[(EventID=4688)]]" /f:xml > "%R%\events_4688.xml"
for %%F in ("%R%\events_4688.xml") do echo Saved %%~zF bytes of process events to %%F
rem 2026-12-08: connection events 5156/5157 (only present after setup_net_vm.bat turned the audit on)
python -I "%~dp0export_net_events.py" "%R%"
python -I "%~dp0redact.py" "%R%"
pause
endlocal
