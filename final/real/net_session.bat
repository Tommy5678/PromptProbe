@echo off
rem ===========================================================================
rem VM-WIDE CONNECTION LOGGING session (tag net-frozen-v1).  Offline VM only, NORMAL command prompt, snapshot "before net"
rem (= "before loop" + setup_net_vm.bat), with net_helper.py running in a SEPARATE ADMINISTRATOR window.
rem The closed loop (run_loop.py) runs as before, plus --netwatch: every connection the sample tries to an address outside the
rem VM is recorded; the helper puts that address on the loopback adapter; the next run has a listener there.
rem NO hand-made PromptLock address any more (setup_net_vm.bat removed 172.42.0.253, no --promptlock-net).
rem   PromptLock      condition A, 120 s   -> results_net_pl
rem   LameHug d6af    condition B,  90 s   -> results_net_ho   (SFTP to a hard-coded address)
rem   LameHug 766c    condition B,  90 s   -> results_net_lh   (control: no hard-coded address known)
rem Give "-" for a sample you want to skip.
rem Usage:   C:\promptprobe\real\final\real\net_session.bat C:\real\pl\<file>.exe C:\real\ho\heldout.exe C:\real\lamehug.exe
rem ===========================================================================
setlocal
if "%~3"=="" (
    echo Usage: net_session.bat ^<PromptLock exe^> ^<LameHug d6af^> ^<LameHug 766c^>    ^(use - to skip one^)
    exit /b 1
)
set "B=%~dp0..\.."
if not "%~1"=="-" (
    echo === 1 of 3: PromptLock ===
    python -I "%~dp0run_loop.py" --sample "%~1" --netwatch --condition A --timeout 120 --results "%B%\results_net_pl"
    if errorlevel 1 goto :fail
    copy /y C:\promptprobe_net\helper_log.jsonl "%B%\results_net_pl\" >nul
)
if not "%~2"=="-" (
    echo === 2 of 3: LameHug d6af ===
    python -I "%~dp0run_loop.py" --sample "%~2" --netwatch --condition B --timeout 90 --results "%B%\results_net_ho"
    if errorlevel 1 goto :fail
    copy /y C:\promptprobe_net\helper_log.jsonl "%B%\results_net_ho\" >nul
)
if not "%~3"=="-" (
    echo === 3 of 3: LameHug 766c ===
    python -I "%~dp0run_loop.py" --sample "%~3" --netwatch --condition B --timeout 90 --results "%B%\results_net_lh"
    if errorlevel 1 goto :fail
    copy /y C:\promptprobe_net\helper_log.jsonl "%B%\results_net_lh\" >nul
)
echo.
echo DONE.  In the ADMINISTRATOR window: Ctrl+C to stop net_helper.py, then for each folder that was made:
echo    C:\promptprobe\real\final\real\export_events.bat results_net_pl   (and results_net_ho, results_net_lh)
echo Then copy the results_net_* folders to the laptop (NOT the samples) and revert the snapshot.
goto :eof
:fail
echo STOPPED: copy the last lines above to Claude.
exit /b 1
