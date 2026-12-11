@echo off
rem ===========================================================================
rem PromptLock (second real family), PHASE 1: static look inside the Go program.  NOTHING IS RUN.  Offline VM only.
rem Usage (normal command prompt):   C:\promptprobe\real\final\real\pl_static.bat            (finds the .exe in C:\real\pl)
rem                                  C:\promptprobe\real\final\real\pl_static.bat C:\real\pl\<file>
rem Output: C:\promptprobe\real\results_pl_static\   (keys redacted; checked before the script ends)
rem ===========================================================================
setlocal
set "B=%~dp0..\.."
set "S=%~1"
if "%S%"=="" for %%F in (C:\real\pl\*) do set "S=%%F"
if "%S%"=="" (
    echo No file found in C:\real\pl. Extract the zip there first.
    exit /b 1
)
echo Sample: %S%
python -I "%~dp0go_peek.py" "%S%" --out "%B%\results_pl_static"
if errorlevel 1 (
    echo STOPPED: copy the last lines above to Claude.
    exit /b 1
)
certutil -hashfile "%S%" SHA256 > "%B%\results_pl_static\sha256.txt"
type "%B%\results_pl_static\sha256.txt"
echo.
echo DONE. Copy the folder %B%\results_pl_static to the laptop as promptprobe\results\real_pl_static\ (NOT the sample).
endlocal
