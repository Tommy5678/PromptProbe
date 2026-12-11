@echo off
rem ===========================================================================
rem Saves Windows' own records for a ROUND folder (one sub-folder per program, e.g. results_round8v2): process starts
rem (event 4688, with command lines) and connection events (5156/5157 of the sample programs) next to the results.
rem export_events.bat expects a single-sample folder (with session.json); this one is for the round sessions.
rem VM only, Run as administrator (only administrators may read the Security log).  Reads the log; changes nothing.
rem Usage:   C:\promptprobe\real\final\real\export_round_events.bat results_round8v2
rem ===========================================================================
setlocal
net session >nul 2>&1
if errorlevel 1 (
    echo ERROR: right-click the Command Prompt and choose "Run as administrator".
    exit /b 1
)
if "%~1"=="" (
    echo Usage: export_round_events.bat ^<round results folder name^>
    exit /b 1
)
set "R=%~dp0..\..\%~1"
if not exist "%R%\" (
    echo ERROR: %R% not found.
    exit /b 1
)
wevtutil qe Security /q:"*[System[(EventID=4688)]]" /f:xml > "%R%\events_4688.xml"
for %%F in ("%R%\events_4688.xml") do echo Saved %%~zF bytes of process events to %%F
python -I "%~dp0export_net_events.py" "%R%"
for /d %%D in ("%R%\*") do python -I "%~dp0redact.py" "%%D"
endlocal
