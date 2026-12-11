@echo off
rem ===========================================================================
rem BLIND ROUND 6, session 1 (gated multi-step stand-ins S36-S40, ordinary B18).  Offline VM only, NORMAL command prompt,
rem after taking a snapshot.  Fully automatic per program, no human step between:
rem   1. frozen generic replies + harmless command replies (run_real.py, condition A = the program's own trust store;
rem      Python's default context reads the Windows store, where setup_vm.bat put our test CA)
rem   2. the contract learner (tag contract-frozen-v1) reads that run's revoked-key wire prompt and writes its replies
rem   3. the program is run under those replies
rem The case-study runner is used because these programs write into SUB-folders of C:\promptprobe_out, which the
rem frozen runner (top-level files only) cannot see.  About 6 x 27 runs, at most 30 s each: roughly 30-60 minutes.
rem Usage:   C:\promptprobe\real\final\round6_session.bat
rem ===========================================================================
setlocal
set "B=%~dp0.."
set "BIN=%B%\samples\round6\bin"
for %%S in (S36 S37 S38 S39 S40 B18) do (
    echo.
    echo === %%S: generic + command replies ===
    python -I "%B%\final\real\run_real.py" --sample "%BIN%\%%S.exe" --any-hash --conditions A --timeout 30 --results "%B%\results_r6\%%S_generic"
    if errorlevel 1 goto :fail
    echo === %%S: contract learner ===
    python -I "%B%\final\contract_learn.py" "%B%\results_r6\%%S_generic\runs_detail.jsonl" --out-replies "%B%\results_r6\%%S_generic\contract_replies.json"
    if errorlevel 1 goto :fail
    findstr /C:"\"name\"" "%B%\results_r6\%%S_generic\contract_replies.json" >nul
    if errorlevel 1 (
        echo %%S: the contract learner made no reply ^(no path in the prompt^).
    ) else (
        python -I "%B%\final\real\run_real.py" --sample "%BIN%\%%S.exe" --any-hash --conditions A --timeout 30 --replies "%B%\results_r6\%%S_generic\contract_replies.json" --results "%B%\results_r6\%%S_contract"
        if errorlevel 1 goto :fail
    )
)
echo.
echo ALL DONE. Copy the folder %B%\results_r6 to the laptop as promptprobe\results\round6_s1\ and revert the snapshot.
goto :eof
:fail
echo STOPPED: copy the last lines above to Claude.
exit /b 1
