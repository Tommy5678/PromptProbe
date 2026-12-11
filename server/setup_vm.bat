@echo off
REM ======================================================================
REM  setup_vm.bat - prepares the OFFLINE analysis VM for PromptProbe.
REM  RUN ONLY INSIDE THE VMware WINDOWS VM, as Administrator
REM  (right-click -> "Run as administrator").
REM
REM  What it does (each step prints what happened):
REM   1. safety check: refuses to run unless this machine is a VMware VM
REM   2. hosts file: points every LLM provider name to 127.0.0.1, so the
REM      samples talk to our fake_llm.py instead of the internet
REM   3. trusts our own test CA (ca.crt) in the Local Machine Root store,
REM      so WinINet/WinHTTP accept fake_llm.py's certificate
REM   4. turns off WinINet's certificate revocation check for this user
REM      (the VM is offline, a revocation lookup could only fail)
REM   5. creates C:\promptprobe_out\ (the only folder samples may write to)
REM   6. checks: name resolution and Python
REM  Running it twice is fine: nothing is added twice.
REM ======================================================================
setlocal
set "HERE=%~dp0"
set "HOSTS=%SystemRoot%\System32\drivers\etc\hosts"

REM ---- 0. admin? ----
net session >nul 2>&1
if errorlevel 1 (
    echo ERROR: please run this file as Administrator.
    pause
    exit /b 1
)

REM ---- 1. only inside a VMware VM ----
powershell -NoProfile -Command "if ((Get-CimInstance Win32_ComputerSystem).Manufacturer -match 'VMware') { exit 0 } else { exit 1 }"
if errorlevel 1 (
    echo ERROR: this does not look like a VMware VM. Refusing to change hosts file / certificates.
    echo        setup_vm.bat must only run inside the analysis VM.
    pause
    exit /b 1
)
echo [1/6] OK: running inside a VMware VM.

REM ---- 2. hosts file ----
findstr /C:"# PromptProbe redirect" "%HOSTS%" >nul 2>&1
if errorlevel 1 (
    >>"%HOSTS%" echo.
    >>"%HOSTS%" echo # PromptProbe redirect - LLM providers to the local fake server
    for %%H in (api.openai.com generativelanguage.googleapis.com router.huggingface.co api-inference.huggingface.co api.anthropic.com) do (
        >>"%HOSTS%" echo 127.0.0.1 %%H
    )
    echo [2/6] Added hosts entries for 5 provider names -^> 127.0.0.1
) else (
    echo [2/6] hosts entries already present, nothing added.
)
ipconfig /flushdns >nul

REM ---- 3. trust our CA ----
if not exist "%HERE%ca.crt" (
    echo ERROR: ca.crt not found next to this script ^(%HERE%^). Copy server\ca.crt into the VM.
    pause
    exit /b 1
)
certutil -addstore -f Root "%HERE%ca.crt" >nul
if errorlevel 1 (
    echo ERROR: certutil could not add ca.crt to the Root store.
    pause
    exit /b 1
)
echo [3/6] Installed "PromptProbe Test Root CA" into Local Machine \ Trusted Root.

REM ---- 4. WinINet: no revocation check (VM only) ----
reg add "HKCU\Software\Microsoft\Windows\CurrentVersion\Internet Settings" /v CertificateRevocation /t REG_DWORD /d 0 /f >nul
echo [4/6] WinINet certificate revocation check turned off for this user.

REM ---- 5. output folder ----
if not exist "C:\promptprobe_out" mkdir "C:\promptprobe_out"
echo [5/6] Folder C:\promptprobe_out\ is ready.

REM ---- 6. checks ----
echo [6/6] Checks:
ping -n 1 -w 500 api.openai.com | findstr /C:"127.0.0.1" >nul
if errorlevel 1 (
    echo   WARNING: api.openai.com does not resolve to 127.0.0.1 yet.
) else (
    echo   OK: api.openai.com resolves to 127.0.0.1
)
where python >nul 2>&1
if errorlevel 1 (
    echo   WARNING: python not found on PATH. Install Python for Windows with "Add python.exe to PATH".
) else (
    echo   OK: python found.
)
echo.
echo Setup done. Next:  python C:\promptprobe\vm\run_all.py
pause
endlocal
