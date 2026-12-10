@echo off
setlocal
set "PYTHONUTF8=1"
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Project .venv not found. Run setup_windows.bat first.
 pause
 exit /b 1
)
if not exist "data\processed\network.json" (
 ".venv\Scripts\python.exe" -m src.integrate
 if errorlevel 1 goto fail
)
if "%~1"=="--update-data" (
 ".venv\Scripts\python.exe" -m src.transit_update --apply
 if errorlevel 1 echo Update unavailable; using previous network.
)
".venv\Scripts\python.exe" -m app.server
if errorlevel 1 goto fail
exit /b 0
:fail
echo Failed. Check the messages above.
pause
exit /b 1
