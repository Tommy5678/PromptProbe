@echo off
rem builds S11..S15 with 32-bit MinGW GCC, nothing is run
set PATH=C:\msys64\mingw32\bin;%PATH%
cd /d "%~dp0"
if not exist bin mkdir bin
for %%N in (S11 S12 S13 S14 S15) do (
    echo building %%N
    gcc -m32 -O0 -static -Wall -Wl,--no-insert-timestamp -o bin\%%N.exe src\%%N.c -lwininet -lwinhttp -luser32
    if errorlevel 1 exit /b 1
)
echo all built
