@echo off
rem ===========================================================================
rem AUTOMATED PIPELINE, one-time VM setup (2026-12-10).  VM ONLY, run ONCE as Administrator on the "before net" snapshot,
rem then take a snapshot named "before pipeline".  The laptop script final/vm_pipeline.py drives everything else through
rem VMware's vmrun (through the hypervisor, not the network: the VM's network adapter stays disconnected).
rem vmrun starts programs with NORMAL rights (UAC), but two steps need admin rights, so they become scheduled tasks that run
rem with highest privileges and are only ever STARTED by the pipeline:
rem   PromptProbeHelper  = net_helper.py (puts learned addresses on the loopback adapter, reads Windows' connection audit)
rem   PromptProbeExport  = export_task.bat (saves events 4688 / 5156 for the folder named in C:\promptprobe_net\export_target.txt)
rem The samples themselves keep running with normal rights (run_real.py refuses to run elevated).
rem Usage (right-click Command Prompt -> Run as administrator):   C:\promptprobe\real\final\real\setup_pipeline_vm.bat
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
set "PY="
for /f "delims=" %%P in ('where python 2^>nul') do if not defined PY set "PY=%%P"
if not defined PY (
    echo ERROR: python not found on PATH.
    exit /b 1
)
echo Python: %PY%
mkdir C:\promptprobe_net 2>nul
schtasks /create /f /tn PromptProbeHelper /tr "%PY% -I C:\promptprobe\real\final\real\net_helper.py" /sc once /st 00:00 /rl highest /ru analyst /rp analyst
if errorlevel 1 goto :fail
schtasks /create /f /tn PromptProbeExport /tr "C:\promptprobe\real\final\real\export_task.bat" /sc once /st 00:00 /rl highest /ru analyst /rp analyst
if errorlevel 1 goto :fail
echo.
echo DONE.  Now take a snapshot named "before pipeline" (VM menu - Snapshot - Take Snapshot).
goto :eof
:fail
echo STOPPED: copy the lines above to Claude.
exit /b 1
