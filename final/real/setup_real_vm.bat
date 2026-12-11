@echo off
REM ======================================================================
REM  setup_real_vm.bat - extra VM preparation for the REAL-sample case study.
REM  RUN ONLY INSIDE THE OFFLINE VMware VM, as Administrator, AFTER server\setup_vm.bat
REM  has been run once (that one installs our test CA and the provider names).
REM  Every change here is inside the VM and disappears when the snapshot is reverted.
REM
REM   1. safety: VMware VM only
REM   2. hosts file: huggingface.co, stayathomeclasses.com, webhook.site -> 127.0.0.1
REM      (hub look-ups and the sample's reported upload hosts reach OUR server, not the internet)
REM   3. Windows logs every new process WITH its command line (event 4688), so we
REM      can see the exact commands the sample runs (cmd.exe is otherwise just "cmd.exe")
REM   4. Microsoft Defender: do not scan C:\real and C:\promptprobe (otherwise it deletes
REM      the sample before we can look at it)
REM   5. folders C:\real and C:\promptprobe_out
REM ======================================================================
setlocal
set "HOSTS=%SystemRoot%\System32\drivers\etc\hosts"

net session >nul 2>&1
if errorlevel 1 (
    echo ERROR: please run this file as Administrator.
    pause
    exit /b 1
)
powershell -NoProfile -Command "if ((Get-CimInstance Win32_ComputerSystem).Manufacturer -match 'VMware') { exit 0 } else { exit 1 }"
if errorlevel 1 (
    echo ERROR: this does not look like a VMware VM. Refusing.
    pause
    exit /b 1
)
echo [1/5] OK: running inside a VMware VM.

findstr /C:"# PromptProbe real-sample redirect" "%HOSTS%" >nul 2>&1
if errorlevel 1 (
    >>"%HOSTS%" echo.
    >>"%HOSTS%" echo # PromptProbe real-sample redirect - hub and upload hosts to the local fake server
    for %%H in (huggingface.co stayathomeclasses.com webhook.site) do (
        >>"%HOSTS%" echo 127.0.0.1 %%H
    )
    echo [2/5] Added hosts entries: huggingface.co stayathomeclasses.com webhook.site -^> 127.0.0.1
) else (
    echo [2/5] real-sample hosts entries already present.
)
findstr /C:"router.huggingface.co" "%HOSTS%" >nul 2>&1
if errorlevel 1 (
    echo ERROR: router.huggingface.co is not in the hosts file. Run server\setup_vm.bat first.
    pause
    exit /b 1
)
ipconfig /flushdns >nul

REM Process Creation audit (GUID = subcategory "Process Creation", works in every Windows language)
auditpol /set /subcategory:{0CCE922B-69AE-11D9-BED3-505054503030} /success:enable >nul
reg add "HKLM\Software\Microsoft\Windows\CurrentVersion\Policies\System\Audit" /v ProcessCreationIncludeCmdLine_Enabled /t REG_DWORD /d 1 /f >nul
echo [3/5] Process creation events (4688) with command lines turned on.

powershell -NoProfile -Command "try { Add-MpPreference -ExclusionPath 'C:\real','C:\promptprobe' -ErrorAction Stop; exit 0 } catch { exit 1 }"
if errorlevel 1 (
    echo [4/5] WARNING: could not add Defender exclusions. If Defender deletes the sample, turn off
    echo       "Real-time protection" in Windows Security INSIDE THE VM, then try again.
) else (
    echo [4/5] Defender will not scan C:\real and C:\promptprobe.
)

if not exist "C:\real" mkdir "C:\real"
if not exist "C:\promptprobe_out" mkdir "C:\promptprobe_out"
echo [5/5] Folders C:\real and C:\promptprobe_out are ready.

echo.
ping -n 1 -w 500 huggingface.co | findstr /C:"127.0.0.1" >nul
if errorlevel 1 (echo   WARNING: huggingface.co does not resolve to 127.0.0.1) else (echo   OK: huggingface.co -^> 127.0.0.1)
REM (nslookup is not used: it exits with 0 even when the name cannot be found)
powershell -NoProfile -Command "try { [System.Net.Dns]::GetHostAddresses('www.microsoft.com') | Out-Null; exit 1 } catch { exit 0 }"
if errorlevel 1 (echo   WARNING: the VM can resolve internet names. Disconnect the network adapter.) else (echo   OK: no internet name lookup)
echo.
echo Setup done.  Now close this window and open a NORMAL (not administrator) command prompt.
pause
endlocal
