@echo off
rem ===========================================================================
rem CONNECTION LOGGING CONTROL on the round 6 and 7 stand-ins (tag net-frozen-v1): the closed loop of loop_round67.bat plus
rem --netwatch.  Expected: no connection to an address outside the VM, the same flags as before (results\loop_r67).
rem Offline VM only, NORMAL command prompt, snapshot "before net", net_helper.py running in an ADMINISTRATOR window.
rem The stand-ins PARSE replies and never execute them.  Roughly 40-90 minutes.
rem Usage:   C:\promptprobe\real\final\net_round67.bat
rem ===========================================================================
setlocal
set "B=%~dp0.."
set "R=%B%\results_net_r67"
for %%S in (S36 S37 S38 S39 S40 B18) do (
    echo.
    echo === round 6: %%S ===
    python -I "%B%\final\real\run_loop.py" --sample "%B%\samples\round6\bin\%%S.exe" --any-hash --netwatch --condition A --timeout 30 --results "%R%\%%S"
    if errorlevel 1 goto :fail
)
for %%S in (S41 S42 S43 S44 S45 B19) do (
    echo.
    echo === round 7: %%S ===
    python -I "%B%\final\real\run_loop.py" --sample "%B%\samples\round7\bin\%%S.exe" --any-hash --netwatch --condition A --timeout 30 --results "%R%\%%S"
    if errorlevel 1 goto :fail
)
copy /y C:\promptprobe_net\helper_log.jsonl "%R%\" >nul
echo.
echo ALL DONE. Stop net_helper.py (Ctrl+C), copy the folder %R% to the laptop as promptprobe\results\net_r67\ and revert the snapshot.
goto :eof
:fail
echo STOPPED: copy the last lines above to Claude.
exit /b 1
