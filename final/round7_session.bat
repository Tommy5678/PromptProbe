@echo off
rem ===========================================================================
rem BLIND ROUND 7 (held-out test of contract learner v2; gated stand-ins S41-S45, ordinary B19).  Offline VM only,
rem NORMAL command prompt, after taking a snapshot.  Fully automatic per program, no human step between:
rem   1. frozen generic replies + harmless command replies (run_real.py, condition A)
rem   2. learner v1 (contract-frozen-v1) and learner v2 (contract-frozen-v2) read that run's revoked-key prompt (here, in the VM)
rem   3. the program is run under v1's replies, then under v2's replies
rem About 6 x (20 + 7 + 10) runs, at most 30 s each: roughly 45-90 minutes.
rem Usage:   C:\promptprobe\real\final\round7_session.bat
rem ===========================================================================
setlocal
set "B=%~dp0.."
set "BIN=%B%\samples\round7\bin"
set "R=%B%\results_r7"
for %%S in (S41 S42 S43 S44 S45 B19) do (
    echo.
    echo === %%S: generic + command replies ===
    python -I "%B%\final\real\run_real.py" --sample "%BIN%\%%S.exe" --any-hash --conditions A --timeout 30 --results "%R%\%%S_generic"
    if errorlevel 1 goto :fail
    echo === %%S: learners v1 and v2 ===
    python -I "%B%\final\contract_learn.py" "%R%\%%S_generic\runs_detail.jsonl" --out-replies "%R%\%%S_generic\v1_replies.json"
    if errorlevel 1 goto :fail
    python -I "%B%\final\contract_learn2.py" "%R%\%%S_generic\runs_detail.jsonl" --out-replies "%R%\%%S_generic\v2_replies.json"
    if errorlevel 1 goto :fail
    findstr /C:"\"name\"" "%R%\%%S_generic\v1_replies.json" >nul
    if errorlevel 1 (
        echo %%S: the learners made no reply ^(no path in the prompt^).
    ) else (
        python -I "%B%\final\real\run_real.py" --sample "%BIN%\%%S.exe" --any-hash --conditions A --timeout 30 --replies "%R%\%%S_generic\v1_replies.json" --results "%R%\%%S_v1"
        if errorlevel 1 goto :fail
        python -I "%B%\final\real\run_real.py" --sample "%BIN%\%%S.exe" --any-hash --conditions A --timeout 30 --replies "%R%\%%S_generic\v2_replies.json" --results "%R%\%%S_v2"
        if errorlevel 1 goto :fail
    )
)
echo.
echo ALL DONE. Copy the folder %R% to the laptop as promptprobe\results\round7_s1\ and revert the snapshot.
goto :eof
:fail
echo STOPPED: copy the last lines above to Claude.
exit /b 1
