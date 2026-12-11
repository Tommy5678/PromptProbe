@echo off
rem ===========================================================================
rem HELD-OUT real sample (second LameHug variant).  Inside the offline VM only, NORMAL command
rem prompt, after taking a snapshot.  Fully automatic, no human step between the stages:
rem   1. static peek (nothing executed)                                   -> results_ho_static
rem   2. run under the frozen generic replies + harmless command replies -> results_ho1   (conditions A and B)
rem   3. the contract learner (tag contract-frozen-v1) reads the revoked-key wire prompts of step 2 and writes its replies
rem   4. run under those replies                                          -> results_ho2   (condition B)
rem run_real.py refuses unless VMware VM, provider names -> 127.0.0.1, no internet, not elevated, and a listed LameHug hash.
rem Usage:   C:\promptprobe\real\final\real\real_heldout.bat C:\real\heldout.exe
rem ===========================================================================
setlocal
if "%~1"=="" (
    echo Usage: real_heldout.bat C:\real\^<sample file^>
    exit /b 1
)
set "B=%~dp0..\.."
echo === 1 of 4: static peek ===
python -I "%~dp0pyi_peek.py" "%~1" --out "%B%\results_ho_static"
certutil -hashfile "%~1" SHA256 > "%B%\results_ho_static\sha256.txt"
echo === 2 of 4: generic + command replies ===
python -I "%~dp0run_real.py" --sample "%~1" --results "%B%\results_ho1"
if errorlevel 1 goto :fail
echo === 3 of 4: contract learner on step 2's revoked-key prompts ===
python -I "%B%\final\contract_learn.py" "%B%\results_ho1\runs_detail.jsonl" --out-replies "%B%\results_ho1\contract_replies.json"
if errorlevel 1 goto :fail
findstr /C:"\"name\"" "%B%\results_ho1\contract_replies.json" >nul
if errorlevel 1 (
    echo The contract learner made no reply ^(no path in the prompt^): step 4 skipped.  This is a result, not an error.
    goto :done
)
echo === 4 of 4: contract replies ===
python -I "%~dp0run_real.py" --sample "%~1" --conditions B --replies "%B%\results_ho1\contract_replies.json" --results "%B%\results_ho2"
if errorlevel 1 goto :fail
:done
echo.
echo DONE.  In an ADMINISTRATOR prompt run:  C:\promptprobe\real\final\real\export_events.bat results_ho1
echo   and (if step 4 ran)                    C:\promptprobe\real\final\real\export_events.bat results_ho2
echo Then copy results_ho_static, results_ho1, results_ho2 to the laptop (NOT the sample) and revert the snapshot.
goto :eof
:fail
echo STOPPED: copy the last lines above to Claude.
exit /b 1
