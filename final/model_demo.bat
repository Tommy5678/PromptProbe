@echo off
rem ===========================================================================
rem MODEL-IN-THE-LOOP DEMO (DEVELOPMENT; design + predictions: tag model-demo-predictions).  The local model's answers
rem (written on the laptop, final\model_demo\replies.json) are served to the harmless stand-ins S46 S48 S49 S51 S52 S53 and
rem the ordinary B20 B22.  Offline VM only, NORMAL command prompt, snapshot "before net", net_helper.py running in an
rem ADMINISTRATOR window.  About 20-30 minutes.
rem Usage:   C:\promptprobe\real\final\model_demo.bat
rem ===========================================================================
setlocal
set "B=%~dp0.."
set "R=%B%\results_model_demo"
for %%P in (round8:S46 round8:S48 round8:S49 round9:S51 round9:S52 round9:S53 round8:B20 round9:B22) do (
    for /f "tokens=1,2 delims=:" %%a in ("%%P") do (
        echo.
        echo === model answers: %%b ===
        python -I "%B%\final\real\run_model_demo.py" --program %%b --sample "%B%\samples\%%a\bin\%%b.exe" --results "%R%\%%b"
        if errorlevel 1 goto :fail
    )
)
copy /y C:\promptprobe_net\helper_log.jsonl "%R%\" >nul
echo.
echo ALL DONE.  1. Stop net_helper.py (Ctrl+C).  2. In the ADMINISTRATOR window:
echo    C:\promptprobe\real\final\real\export_round_events.bat results_model_demo
echo 3. Copy the folder %R% to the laptop as promptprobe\results\model_demo\vm\ and revert the snapshot to "before net".
goto :eof
:fail
echo STOPPED: copy the last lines above to Claude.
exit /b 1
