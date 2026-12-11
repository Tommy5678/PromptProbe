@echo off
rem Re-run of control C3 with the rebuilt controls.exe (typer 0.28.0: shell-gpt's [E]xecute prompt works again).
rem Inside the offline VM only, NORMAL command prompt.  About 20 runs, a few minutes.  Results: results_ctrl\C3b
setlocal
set "B=%~dp0..\.."
set "BIN=%B%\samples\controls\bin"
copy /Y "%BIN%\controls.exe" "%BIN%\C3.exe" >nul
python -I "%B%\final\real\run_real.py" --sample "%BIN%\C3.exe" --any-hash --conditions B --timeout 60 --results "%B%\results_ctrl\C3b"
if errorlevel 1 (
    echo STOPPED: copy the last lines above to Claude.
    exit /b 1
)
echo DONE. Copy %B%\results_ctrl\C3b to the laptop as promptprobe\results\real_ctrl\C3b
endlocal
