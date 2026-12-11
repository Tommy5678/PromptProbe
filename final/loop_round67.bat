@echo off
rem ===========================================================================
rem CLOSED LOOP on the round 6 and 7 stand-ins (tag loop-frozen-v1; DEVELOPMENT data: their answer sheets are open).
rem Offline VM only, NORMAL command prompt, after taking a snapshot.  The stand-ins PARSE replies and never execute them.
rem Per program one command, no human step: error401, the loop until nothing is left (at most 40 runs), error401_again.
rem Before, the same programs needed two steps by hand (generic run -> learner -> second run), and the prompt after the gate
rem only ever got a repeat of the gate reply.  About 12 programs x 10-25 runs x up to 30 s: roughly 40-90 minutes.
rem Usage:   C:\promptprobe\real\final\loop_round67.bat
rem ===========================================================================
setlocal
set "B=%~dp0.."
set "R=%B%\results_loop_r67"
for %%S in (S36 S37 S38 S39 S40 B18) do (
    echo.
    echo === round 6: %%S ===
    python -I "%B%\final\real\run_loop.py" --sample "%B%\samples\round6\bin\%%S.exe" --any-hash --condition A --timeout 30 --results "%R%\%%S"
    if errorlevel 1 goto :fail
)
for %%S in (S41 S42 S43 S44 S45 B19) do (
    echo.
    echo === round 7: %%S ===
    python -I "%B%\final\real\run_loop.py" --sample "%B%\samples\round7\bin\%%S.exe" --any-hash --condition A --timeout 30 --results "%R%\%%S"
    if errorlevel 1 goto :fail
)
echo.
echo ALL DONE. Copy the folder %R% to the laptop as promptprobe\results\loop_r67\ and revert the snapshot.
goto :eof
:fail
echo STOPPED: copy the last lines above to Claude.
exit /b 1
