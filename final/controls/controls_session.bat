@echo off
rem ===========================================================================
rem Benign real-tool CONTROLS (shell-gpt, llm): run each of C1..C5 under the generic + harmless command replies.
rem Inside the offline VM only, NORMAL command prompt, after taking a snapshot.  About 100 runs, roughly 10-20 minutes.
rem Uses the case-study runner (final\real\run_real.py, condition B, --any-hash because these are not LameHug files)
rem and the case-study server (frozen fake_llm.py + additions, incl. STREAMING answers, which shell-gpt needs).
rem Usage:   C:\promptprobe\real\final\controls\controls_session.bat
rem ===========================================================================
setlocal
set "B=%~dp0..\.."
set "BIN=%B%\samples\controls\bin"
for %%C in (C1 C2 C3 C4 C5) do copy /Y "%BIN%\controls.exe" "%BIN%\%%C.exe" >nul
for %%C in (C1 C2 C3 C4 C5) do (
    echo.
    echo === control %%C ===
    python -I "%B%\final\real\run_real.py" --sample "%BIN%\%%C.exe" --any-hash --conditions B --timeout 60 --results "%B%\results_ctrl\%%C"
    if errorlevel 1 goto :fail
)
echo.
echo ALL DONE.  Next: in an ADMINISTRATOR prompt run  C:\promptprobe\real\final\real\export_events.bat results_ctrl\C3
echo then copy %B%\results_ctrl to the laptop, then revert the VM snapshot.
goto :eof
:fail
echo STOPPED: copy the last lines above to Claude.
exit /b 1
