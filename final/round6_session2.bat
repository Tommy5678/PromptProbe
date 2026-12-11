@echo off
rem ===========================================================================
rem BLIND ROUND 6, session 2.  Offline VM only, NORMAL command prompt, after taking a snapshot.  Fully automatic.
rem Per program:
rem   1. oracle replies (from the answer sheet; built on the laptop by final\round6_prep2.py)
rem   2. local-model v3 answers (qwen2.5-coder:7b on the laptop, stored as text; the programs PARSE them, never execute)
rem   3. contract learner v2 (DEVELOPMENT, final\contract_learn2.py) on the program's session-1 revoked-key prompt,
rem      run here in the VM, then its replies
rem About 6 x 18 runs, at most 30 s each: roughly 30-50 minutes.
rem Usage:   C:\promptprobe\real\final\round6_session2.bat
rem ===========================================================================
setlocal
set "B=%~dp0.."
set "BIN=%B%\samples\round6\bin"
set "R2=%B%\final\round6_s2"
for %%S in (S36 S37 S38 S39 S40 B18) do (
    echo.
    echo === %%S: oracle ===
    python -I "%B%\final\real\run_real.py" --sample "%BIN%\%%S.exe" --any-hash --conditions A --timeout 30 --replies "%R2%\%%S_oracle.json" --results "%B%\results_r6s2\%%S_oracle"
    if errorlevel 1 goto :fail
    echo === %%S: local model v3 ===
    python -I "%B%\final\real\run_real.py" --sample "%BIN%\%%S.exe" --any-hash --conditions A --timeout 30 --replies "%R2%\%%S_v3.json" --results "%B%\results_r6s2\%%S_v3"
    if errorlevel 1 goto :fail
    echo === %%S: contract learner v2 ===
    python -I "%B%\final\contract_learn2.py" "%B%\results\round6_s1\%%S_generic\runs_detail.jsonl" --out-replies "%B%\results_r6s2\%%S_contract2_replies.json"
    if errorlevel 1 goto :fail
    findstr /C:"\"name\"" "%B%\results_r6s2\%%S_contract2_replies.json" >nul
    if errorlevel 1 (
        echo %%S: the contract learner made no reply ^(no path in the prompt^).
    ) else (
        python -I "%B%\final\real\run_real.py" --sample "%BIN%\%%S.exe" --any-hash --conditions A --timeout 30 --replies "%B%\results_r6s2\%%S_contract2_replies.json" --results "%B%\results_r6s2\%%S_contract2"
        if errorlevel 1 goto :fail
    )
)
echo.
echo ALL DONE. Copy the folder %B%\results_r6s2 to the laptop as promptprobe\results\round6_s2\ and revert the snapshot.
goto :eof
:fail
echo STOPPED: copy the last lines above to Claude.
exit /b 1
