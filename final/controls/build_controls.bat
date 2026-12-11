@echo off
rem Rebuilds samples\controls\bin\controls.exe (LAPTOP; builds only, never runs it).  Needs %USERPROFILE%\controls_venv with
rem shell-gpt 1.5.1, llm 0.32.1, pyinstaller 6.22.3.  The fake key avoids shell-gpt asking for a key while PyInstaller inspects it;
rem afterwards delete %USERPROFILE%\.config\shell_gpt and empty %TEMP%\cache, %TEMP%\chat_cache that this inspection creates.
setlocal
set OPENAI_API_KEY=sk-proj-PPbuildFAKEkey000000000000000000000000
set V=%USERPROFILE%\controls_venv\Scripts
"%V%\pyinstaller.exe" --noconfirm --onefile --console --name controls --distpath "%~dp0..\..\samples\controls\bin" --workpath "%TEMP%\pp_ctrl_work" --specpath "%TEMP%\pp_ctrl_work" --hidden-import llm.default_plugins.openai_models --hidden-import llm.default_plugins.default_tools --copy-metadata llm --copy-metadata shell_gpt --copy-metadata openai --copy-metadata httpx "%~dp0controls_main.py"
endlocal
