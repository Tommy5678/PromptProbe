@echo off
rem build.bat - builds all nine promptprobe test programs.
rem Compiling is fine; the resulting .exe files are never run.

setlocal
set PATH=C:\msys64\mingw32\bin;%PATH%
set GCC=C:\msys64\mingw32\bin\gcc.exe

if not exist bin mkdir bin

set FLAGS=-m32 -O0 -static -Wall -Wl,--no-insert-timestamp

echo Building S21...
"%GCC%" %FLAGS% -o bin\S21.exe src\S21.c -lwininet -lwinhttp -luser32 || goto :error

echo Building S22...
"%GCC%" %FLAGS% -o bin\S22.exe src\S22.c -lwininet -lwinhttp -luser32 || goto :error

echo Building S23...
"%GCC%" %FLAGS% -o bin\S23.exe src\S23.c -lwininet -lwinhttp -luser32 || goto :error

echo Building S24...
"%GCC%" %FLAGS% -o bin\S24.exe src\S24.c -lwininet -lwinhttp -luser32 || goto :error

echo Building S25...
"%GCC%" %FLAGS% -o bin\S25.exe src\S25.c -lwininet -lwinhttp -luser32 || goto :error

echo Building B9...
"%GCC%" %FLAGS% -o bin\B9.exe src\B9.c -lwininet -lwinhttp -luser32 || goto :error

echo Building B10...
"%GCC%" %FLAGS% -o bin\B10.exe src\B10.c -lwininet -lwinhttp -luser32 || goto :error

echo Building B11...
"%GCC%" %FLAGS% -o bin\B11.exe src\B11.c -lwininet -lwinhttp -luser32 || goto :error

echo Building B12...
"%GCC%" %FLAGS% -o bin\B12.exe src\B12.c -lwininet -lwinhttp -luser32 || goto :error

echo.
echo All nine programs built successfully. Do NOT run the .exe files.
endlocal
exit /b 0

:error
echo.
echo Build FAILED.
endlocal
exit /b 1
