@echo off
rem Builds S35 (C, 32-bit, -O2 and -O0) and S33, B17 (C#, x86). Does not run anything it builds.
setlocal
cd /d "%~dp0"
set "PATH=C:\msys64\mingw32\bin;%PATH%"
set "CSC=C:\Windows\Microsoft.NET\Framework\v4.0.30319\csc.exe"

if not exist bin_O2 mkdir bin_O2
if not exist bin_O0 mkdir bin_O0
if not exist bin mkdir bin

echo [build] S35 -O2
gcc -m32 -O2 -static -s -Wall -Wl,--no-insert-timestamp -o bin_O2\S35.exe src\S35.c -lwininet -lwinhttp -luser32 || goto :fail
echo [build] S35 -O0
gcc -m32 -O0 -static -Wall -Wl,--no-insert-timestamp -o bin_O0\S35.exe src\S35.c -lwininet -lwinhttp -luser32 || goto :fail

echo [build] S33
"%CSC%" /nologo /platform:x86 /target:exe /out:bin\S33.exe src\S33.cs || goto :fail
echo [build] B17
"%CSC%" /nologo /platform:x86 /target:exe /out:bin\B17.exe /r:System.Web.Extensions.dll src\B17.cs || goto :fail

echo [build] done
exit /b 0

:fail
echo [build] FAILED
exit /b 1
