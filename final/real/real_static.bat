@echo off
rem ===========================================================================
rem Real-sample case study, PHASE 1: static look inside the sample.  NOTHING IS RUN.  Inside the offline VM only.
rem Usage (normal command prompt):   C:\promptprobe\real\final\real\real_static.bat C:\real\lamehug.exe
rem Output: C:\promptprobe\real\results_static\   (keys redacted; checked before the script ends)
rem ===========================================================================
setlocal
if "%~1"=="" (
    echo Usage: real_static.bat C:\real\^<sample file^>
    exit /b 1
)
set "B=%~dp0..\.."
python -I "%~dp0pyi_peek.py" "%~1" --out "%B%\results_static"
if errorlevel 1 (
    echo STOPPED: copy the last lines above to Claude.
    exit /b 1
)
certutil -hashfile "%~1" SHA256 > "%B%\results_static\sha256.txt"
echo.
echo DONE. Copy the folder %B%\results_static to the laptop (NOT the sample).
endlocal
