@echo off
REM ======================================================================
REM  Builds the PromptProbe BENIGN CONTROL programs B1..B8 as 32-bit Windows .exe files
REM  (same compiler and flags as samples\build.bat).  COMPILING is safe on the laptop;
REM  RUNNING them is not allowed there (only inside the offline VM).
REM  Usage:  samples\benign\build.bat
REM ======================================================================
setlocal
set "HERE=%~dp0"
set "MINGW=C:\msys64\mingw32\bin"
set "GCC=%MINGW%\gcc.exe"
if not exist "%GCC%" (
    echo ERROR: 32-bit gcc not found at "%GCC%"
    exit /b 1
)
set "PATH=%MINGW%;%PATH%"
if not exist "%HERE%bin" mkdir "%HERE%bin"
set FAILED=0
for %%N in (B1 B2 B3 B4 B5 B6 B7 B8) do (
    echo Building %%N ...
    "%GCC%" -m32 -O0 -static -Wall -o "%HERE%bin\%%N.exe" "%HERE%src\%%N.c" -lwininet -lwinhttp -luser32 -Wl,--no-insert-timestamp
    if errorlevel 1 (
        echo   FAILED: %%N
        set FAILED=1
    ) else (
        echo   OK: bin\%%N.exe
    )
)
if "%FAILED%"=="1" exit /b 1
echo All benign controls built.
endlocal
exit /b 0
