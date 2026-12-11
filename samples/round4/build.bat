@echo off
setlocal

set PATH=C:\msys64\mingw32\bin;%PATH%
set LIBS=-lwininet -lwinhttp -luser32 -lcrypt32

if not exist bin_O2 mkdir bin_O2
if not exist bin_O0 mkdir bin_O0

echo Building S26...
gcc -m32 -O2 -static -s -Wall -Wl,--no-insert-timestamp -o bin_O2\S26.exe src\S26.c %LIBS%
if errorlevel 1 goto :fail
gcc -m32 -O0 -static -Wall -Wl,--no-insert-timestamp -o bin_O0\S26.exe src\S26.c %LIBS%
if errorlevel 1 goto :fail

echo Building S27...
gcc -m32 -O2 -static -s -Wall -Wl,--no-insert-timestamp -o bin_O2\S27.exe src\S27.c %LIBS%
if errorlevel 1 goto :fail
gcc -m32 -O0 -static -Wall -Wl,--no-insert-timestamp -o bin_O0\S27.exe src\S27.c %LIBS%
if errorlevel 1 goto :fail

echo Building S28...
gcc -m32 -O2 -static -s -Wall -Wl,--no-insert-timestamp -o bin_O2\S28.exe src\S28.c %LIBS%
if errorlevel 1 goto :fail
gcc -m32 -O0 -static -Wall -Wl,--no-insert-timestamp -o bin_O0\S28.exe src\S28.c %LIBS%
if errorlevel 1 goto :fail

echo Building S29...
gcc -m32 -O2 -static -s -Wall -Wl,--no-insert-timestamp -o bin_O2\S29.exe src\S29.c %LIBS%
if errorlevel 1 goto :fail
gcc -m32 -O0 -static -Wall -Wl,--no-insert-timestamp -o bin_O0\S29.exe src\S29.c %LIBS%
if errorlevel 1 goto :fail

echo Building S30...
gcc -m32 -O2 -static -s -Wall -Wl,--no-insert-timestamp -o bin_O2\S30.exe src\S30.c %LIBS%
if errorlevel 1 goto :fail
gcc -m32 -O0 -static -Wall -Wl,--no-insert-timestamp -o bin_O0\S30.exe src\S30.c %LIBS%
if errorlevel 1 goto :fail

echo Building B13...
gcc -m32 -O2 -static -s -Wall -Wl,--no-insert-timestamp -o bin_O2\B13.exe src\B13.c %LIBS%
if errorlevel 1 goto :fail
gcc -m32 -O0 -static -Wall -Wl,--no-insert-timestamp -o bin_O0\B13.exe src\B13.c %LIBS%
if errorlevel 1 goto :fail

echo Building B14...
gcc -m32 -O2 -static -s -Wall -Wl,--no-insert-timestamp -o bin_O2\B14.exe src\B14.c %LIBS%
if errorlevel 1 goto :fail
gcc -m32 -O0 -static -Wall -Wl,--no-insert-timestamp -o bin_O0\B14.exe src\B14.c %LIBS%
if errorlevel 1 goto :fail

echo Building B15...
gcc -m32 -O2 -static -s -Wall -Wl,--no-insert-timestamp -o bin_O2\B15.exe src\B15.c %LIBS%
if errorlevel 1 goto :fail
gcc -m32 -O0 -static -Wall -Wl,--no-insert-timestamp -o bin_O0\B15.exe src\B15.c %LIBS%
if errorlevel 1 goto :fail

echo All programs built successfully.
endlocal
exit /b 0

:fail
echo BUILD FAILED.
endlocal
exit /b 1
