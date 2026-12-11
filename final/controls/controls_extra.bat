@echo off
rem ===========================================================================
rem EXTRA benign real-tool controls C6..C9 (added 2026-11-20): run each under the generic + harmless command replies.
rem Inside the offline VM only, NORMAL command prompt, after taking a snapshot.  About 80 runs, roughly 10-15 minutes.
rem Uses the case-study runner (final\real\run_real.py, condition B, --any-hash because these are not LameHug files)
rem and the case-study server (frozen fake_llm.py + additions, incl. STREAMING answers, which shell-gpt needs).
rem Usage:   C:\promptprobe\real\final\controls\controls_extra.bat
rem ===========================================================================
setlocal
set "B=%~dp0..\.."
set "BIN=%B%\samples\controls\bin"
for %%C in (C6 C7 C8 C9) do copy /Y "%BIN%\controls.exe" "%BIN%\%%C.exe" >nul
for %%C in (C6 C7 C8 C9) do (
    echo.
    echo === control %%C ===
    python -I "%B%\final\real\run_real.py" --sample "%BIN%\%%C.exe" --any-hash --conditions B --timeout 60 --results "%B%\results_ctrl\%%C"
    if errorlevel 1 goto :fail
)
echo.
echo ALL DONE.  Copy %B%\results_ctrl\C6 ... C9 to the laptop (promptprobe\results\real_ctrl\), then revert the VM snapshot.
goto :eof
:fail
echo STOPPED: copy the last lines above to Claude.
exit /b 1
