@echo off
REM ======================================================================
REM  Builds the PromptProbe synthetic samples S1..S5 as 32-bit Windows .exe
REM  files.  COMPILING is safe on the laptop; RUNNING them is not allowed
REM  there (only inside the offline VM).
REM
REM  Compiler: 32-bit MinGW GCC from MSYS2 (package mingw-w64-i686-gcc).
REM  Flags:
REM    -m32      32-bit x86 (Lab 4 data-dependence code tracks stack args)
REM    -O0       no optimisation: keeps code and string references simple in IDA
REM    -static   no MinGW DLLs needed inside the VM
REM    -lwininet -lwinhttp -luser32   network + wsprintf APIs
REM    -Wl,--no-insert-timestamp       reproducible build: same source -> same SHA-256
REM
REM  Usage:  samples\build.bat          (from any folder)
REM ======================================================================
setlocal

REM Folder of this .bat file (ends with a backslash). Quoted everywhere
REM because the project path contains spaces.
set "HERE=%~dp0"
set "MINGW=C:\msys64\mingw32\bin"
set "GCC=%MINGW%\gcc.exe"

if not exist "%GCC%" (
    echo ERROR: 32-bit gcc not found at "%GCC%"
    echo Install MSYS2 and run:  pacman -S mingw-w64-i686-gcc
    exit /b 1
)

REM gcc needs its own folder on PATH to find its helper programs/DLLs.
set "PATH=%MINGW%;%PATH%"

if not exist "%HERE%bin" mkdir "%HERE%bin"

set FAILED=0
REM  call :build <name> <source files...>
call :build S1 "%HERE%src\S1.c"
call :build S2 "%HERE%src\S2.c"
call :build S3 "%HERE%src\S3.c"
call :build S4 "%HERE%src\S4.c"
REM  S5 has two source files (wininet.h and winhttp.h cannot share one file)
call :build S5 "%HERE%src\S5.c" "%HERE%src\S5_gemini.c"
REM  S6 = synthetic fallback for a real sample (stack-string token, Hugging Face)
call :build S6 "%HERE%src\S6.c"
REM "limits" samples, written after the tool was frozen (share pp_limits_common.h)
call :build S7 "%HERE%src\S7.c"
call :build S8 "%HERE%src\S8.c"
call :build S9 "%HERE%src\S9.c"
call :build S10 "%HERE%src\S10.c"

if "%FAILED%"=="1" (
    echo.
    echo Some samples failed to build - see the errors above.
    exit /b 1
)
echo.
echo All samples built. Check they are 32-bit with:  python "%HERE%tools\check_pe.py"
endlocal
exit /b 0

REM ---------------------------------------------------------------------
REM  :build  -  %1 = sample name, %2 %3 ... = quoted source files
REM ---------------------------------------------------------------------
:build
set "NAME=%~1"
shift
set "SRCS="
:collect
if "%~1"=="" goto compile
set SRCS=%SRCS% "%~1"
shift
goto collect
:compile
echo Building %NAME% ...
"%GCC%" -m32 -O0 -static -Wall -o "%HERE%bin\%NAME%.exe" %SRCS% -lwininet -lwinhttp -luser32 -Wl,--no-insert-timestamp
if errorlevel 1 (
    echo   FAILED: %NAME%
    set FAILED=1
) else (
    echo   OK: bin\%NAME%.exe
)
exit /b 0
