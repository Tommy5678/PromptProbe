@echo off
rem ===========================================================================
rem ROUND 8 AGAIN WITH VERSION 2 (tags loop-frozen-v2, net-frozen-v2): DEVELOPMENT data for v2, because v2 was designed after
rem round 8's misses (few-shot forms, quiet words, UDP from Windows' audit, superseded runs).  Same seven programs, same
rem settings as net_round8.bat.  Offline VM only, NORMAL command prompt, snapshot "before net", net_helper.py (v2) running in
rem an ADMINISTRATOR window and its first lines showing "udp_audit".  About 20-40 minutes.
rem Usage:   C:\promptprobe\real\final\net_round8v2.bat
rem ===========================================================================
setlocal
set "B=%~dp0.."
set "R=%B%\results_round8v2"
for %%S in (S46 S47 S48 S49 S50 B20 B21) do (
    echo.
    echo === round 8 with v2: %%S ===
    python -I "%B%\final\real\run_loop.py" --sample "%B%\samples\round8\bin\%%S.exe" --any-hash --netwatch --condition A --timeout 30 --results "%R%\%%S"
    if errorlevel 1 goto :fail
)
copy /y C:\promptprobe_net\helper_log.jsonl "%R%\" >nul
echo.
echo ALL DONE.  1. Stop net_helper.py (Ctrl+C).  2. In the ADMINISTRATOR window:
echo    C:\promptprobe\real\final\real\export_round_events.bat results_round8v2
echo 3. Copy the folder %R% to the laptop as promptprobe\results\round8v2\ and revert the snapshot.
goto :eof
:fail
echo STOPPED: copy the last lines above to Claude.
exit /b 1
