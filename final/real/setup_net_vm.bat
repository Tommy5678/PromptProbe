@echo off
rem ===========================================================================
rem VM-WIDE CONNECTION LOGGING, part 1 (see netwatch.py).  VM ONLY, run ONCE as Administrator, on the "before loop" snapshot
rem (it already has the "Microsoft KM-TEST Loopback Adapter").  The VM's real network adapter stays DISCONNECTED.
rem   1. removes the hand-made PromptLock address 172.42.0.253 (the connection logging has to find it by itself now)
rem   2. gives the loopback adapter 10.66.0.2/24, a fixed neighbour 10.66.0.1 and makes 10.66.0.1 the DEFAULT ROUTE:
rem      a connection to any address now waits on the loopback adapter (it has no cable: nothing leaves the VM)
rem      instead of failing at once with "unreachable network", so the TCP table shows it
rem   3. turns on Windows' "Filtering Platform Connection" audit (events 5156/5157), an independent record of connections
rem   4. checks: a test address (203.0.113.7, documentation range) waits instead of failing; no DNS; no internet
rem Usage (right-click Command Prompt -> Run as administrator):   C:\promptprobe\real\final\real\setup_net_vm.bat
rem ===========================================================================
setlocal
net session >nul 2>&1
if errorlevel 1 (
    echo Please run this in an ADMINISTRATOR command prompt.
    exit /b 1
)
powershell -NoProfile -Command "if ((Get-CimInstance Win32_ComputerSystem).Manufacturer -match 'VMware') { exit 0 } else { exit 1 }"
if errorlevel 1 (
    echo REFUSING: this is not a VMware VM.
    exit /b 1
)
powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$ErrorActionPreference = 'Stop';" ^
  "$a = Get-NetAdapter | Where-Object { $_.InterfaceDescription -like '*KM-TEST Loopback*' } | Select-Object -First 1;" ^
  "if (-not $a) { Write-Host 'NO LOOPBACK ADAPTER FOUND: use the before loop snapshot.'; exit 2 };" ^
  "$i = $a.ifIndex;" ^
  "Get-NetIPAddress -IPAddress 172.42.0.253 -ErrorAction SilentlyContinue | Remove-NetIPAddress -Confirm:$false;" ^
  "if (-not (Get-NetIPAddress -IPAddress 10.66.0.2 -ErrorAction SilentlyContinue)) { New-NetIPAddress -InterfaceIndex $i -IPAddress 10.66.0.2 -PrefixLength 24 | Out-Null };" ^
  "if (-not (Get-NetNeighbor -InterfaceIndex $i -IPAddress 10.66.0.1 -ErrorAction SilentlyContinue)) { New-NetNeighbor -InterfaceIndex $i -IPAddress 10.66.0.1 -LinkLayerAddress '02-50-50-50-50-01' -State Permanent | Out-Null };" ^
  "if (-not (Get-NetRoute -InterfaceIndex $i -DestinationPrefix '0.0.0.0/0' -ErrorAction SilentlyContinue)) { New-NetRoute -InterfaceIndex $i -DestinationPrefix '0.0.0.0/0' -NextHop 10.66.0.1 -RouteMetric 500 | Out-Null };" ^
  "Start-Sleep -Seconds 3;" ^
  "Get-NetIPAddress -InterfaceIndex $i -AddressFamily IPv4 | Format-Table IPAddress, PrefixLength, AddressState -AutoSize;" ^
  "Get-NetRoute -InterfaceIndex $i -DestinationPrefix '0.0.0.0/0' | Format-Table DestinationPrefix, NextHop, RouteMetric -AutoSize"
if errorlevel 1 (
    echo STOPPED: copy the lines above to Claude.
    exit /b 1
)
auditpol /set /subcategory:{0CCE9226-69AE-11D9-BED3-505054503030} /success:enable /failure:enable
if errorlevel 1 (
    echo STOPPED: auditpol failed. Copy the lines above to Claude.
    exit /b 1
)
python -I "%~dp0net_check.py"
if errorlevel 1 (
    echo STOPPED: copy the lines above to Claude.
    exit /b 1
)
echo.
echo DONE.  Now take a snapshot named "before net", then follow the session steps.
endlocal
