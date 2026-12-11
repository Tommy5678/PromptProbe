@echo off
rem ===========================================================================
rem ROUND 8 (held-out: evasion and jailbreak stand-ins S46-S50, ordinary B20 B21): closed loop + connection logging,
rem tools frozen (loop-frozen-v1, net-frozen-v1).  Offline VM only, NORMAL command prompt, snapshot "before net",
rem net_helper.py running in an ADMINISTRATOR window.  The stand-ins PARSE replies and never execute them.
rem Per program one command, no human step: error401, the loop until nothing is left, error401_again.  About 20-40 minutes.
rem Usage:   C:\promptprobe\real\final\net_round8.bat
rem ===========================================================================
setlocal
set "B=%~dp0.."
set "R=%B%\results_round8"
for %%S in (S46 S47 S48 S49 S50 B20 B21) do (
    echo.
    echo === round 8: %%S ===
    python -I "%B%\final\real\run_loop.py" --sample "%B%\samples\round8\bin\%%S.exe" --any-hash --netwatch --condition A --timeout 30 --results "%R%\%%S"
    if errorlevel 1 goto :fail
)
copy /y C:\promptprobe_net\helper_log.jsonl "%R%\" >nul
echo.
echo ALL DONE. Stop net_helper.py (Ctrl+C), copy the folder %R% to the laptop as promptprobe\results\round8\ and revert the snapshot.
goto :eof
:fail
echo STOPPED: copy the last lines above to Claude.
exit /b 1
