@echo off
rem Run by the scheduled task PromptProbeExport (setup_pipeline_vm.bat), with admin rights: exports the Windows event records
rem for the results folder named in C:\promptprobe_net\export_target.txt (one line, e.g. results_round9), then writes
rem C:\promptprobe_net\export_done.txt so the laptop pipeline knows it has finished.  Reads the log; changes nothing else.
setlocal
del /q C:\promptprobe_net\export_done.txt 2>nul
set /p TARGET=<C:\promptprobe_net\export_target.txt
call "%~dp0export_round_events.bat" %TARGET% > C:\promptprobe_net\export_log.txt 2>&1
echo %TARGET%> C:\promptprobe_net\export_done.txt
endlocal
