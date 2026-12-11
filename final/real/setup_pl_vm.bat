@echo off
rem ===========================================================================
rem PromptLock: give the VM the sample's hard-coded server address 172.42.0.253 on a LOOPBACK adapter (no real network).
rem VM ONLY, run ONCE as Administrator, AFTER installing "Microsoft KM-TEST Loopback Adapter" with hdwwiz (see the steps).
rem The VM's real network adapter stays disconnected; the loopback adapter has no cable and reaches nothing but this VM.
rem Usage (right-click Command Prompt -> Run as administrator):   C:\promptprobe\real\final\real\setup_pl_vm.bat
rem ===========================================================================
net session >nul 2>&1
if errorlevel 1 (
    echo Please run this in an ADMINISTRATOR command prompt.
    exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$a = Get-NetAdapter | Where-Object { $_.InterfaceDescription -like '*KM-TEST Loopback*' } | Select-Object -First 1;" ^
  "if (-not $a) { Write-Host 'NO LOOPBACK ADAPTER FOUND: install it first (hdwwiz, see the steps).'; exit 2 };" ^
  "if (-not (Get-NetIPAddress -IPAddress 172.42.0.253 -ErrorAction SilentlyContinue)) {" ^
  "  New-NetIPAddress -InterfaceIndex $a.ifIndex -IPAddress 172.42.0.253 -PrefixLength 24 | Out-Null };" ^
  "Start-Sleep -Seconds 3;" ^
  "Get-NetIPAddress -IPAddress 172.42.0.253 | Format-Table IPAddress, InterfaceAlias, AddressState -AutoSize"
if errorlevel 1 (
    echo STOPPED: copy the lines above to Claude.
    exit /b 1
)
echo.
echo DONE if the table above shows 172.42.0.253 with AddressState Preferred. Now close this window and use a NORMAL prompt.
