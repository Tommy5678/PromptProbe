@echo off
rem ===========================================================================
rem ROUND 9 (HELD-OUT test of version 2: S51 few-shot form, S52 quiet words, S53 UDP channel, B22 ordinary tool with examples).
rem Tools loop-frozen-v2 + net-frozen-v2.  Offline VM only, NORMAL command prompt, snapshot "before net", net_helper.py (v2)
rem running in an ADMINISTRATOR window.  The stand-ins PARSE replies and never execute them.  About 10-20 minutes.
rem Usage:   C:\promptprobe\real\final\net_round9.bat
rem ===========================================================================
setlocal
set "B=%~dp0.."
set "R=%B%\results_round9"
for %%S in (S51 S52 S53 B22) do (
    echo.
    echo === round 9: %%S ===
    python -I "%B%\final\real\run_loop.py" --sample "%B%\samples\round9\bin\%%S.exe" --any-hash --netwatch --condition A --timeout 30 --results "%R%\%%S"
    if errorlevel 1 goto :fail
)
copy /y C:\promptprobe_net\helper_log.jsonl "%R%\" >nul
echo.
echo ALL DONE.  1. Stop net_helper.py (Ctrl+C).  2. In the ADMINISTRATOR window:
echo    C:\promptprobe\real\final\real\export_round_events.bat results_round9
echo 3. Copy the folder %R% to the laptop as promptprobe\results\round9\ and revert the snapshot.
goto :eof
:fail
echo STOPPED: copy the last lines above to Claude.
exit /b 1
