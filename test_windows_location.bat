@echo off
setlocal
set "PYTHONUTF8=1"
cd /d "%~dp0"
if not exist ".venv-build\Scripts\python.exe" (
 echo Existing .venv-build not found. Use the original project folder or run build_windows.bat to create the build environment.
 pause
 exit /b 1
)
".venv-build\Scripts\python.exe" -c "import webview" || goto fail
".venv-build\Scripts\python.exe" desktop_launcher.py --port 8766
if errorlevel 1 goto fail
exit /b 0
:fail
echo Cannot open the Windows test app. See messages above.
pause
exit /b 1
