@echo off
setlocal
set PATH=C:\msys64\mingw32\bin;%PATH%

if not exist bin mkdir bin

echo Building S16...
gcc -m32 -O0 -static -Wall -Wl,--no-insert-timestamp -o bin\S16.exe src\S16.c -lwininet -lwinhttp -luser32
if errorlevel 1 goto :fail

echo Building S17...
gcc -m32 -O0 -static -Wall -Wl,--no-insert-timestamp -o bin\S17.exe src\S17.c -lwininet -lwinhttp -luser32
if errorlevel 1 goto :fail

echo Building S18...
gcc -m32 -O0 -static -Wall -Wl,--no-insert-timestamp -o bin\S18.exe src\S18.c -lwininet -lwinhttp -luser32
if errorlevel 1 goto :fail

echo Building S19...
gcc -m32 -O0 -static -Wall -Wl,--no-insert-timestamp -o bin\S19.exe src\S19.c -lwininet -lwinhttp -luser32
if errorlevel 1 goto :fail

echo Building S20...
gcc -m32 -O0 -static -Wall -Wl,--no-insert-timestamp -o bin\S20.exe src\S20.c -lwininet -lwinhttp -luser32
if errorlevel 1 goto :fail

echo All five programs built successfully. Binaries are in bin\. Do not run them.
exit /b 0

:fail
echo Build failed.
exit /b 1
