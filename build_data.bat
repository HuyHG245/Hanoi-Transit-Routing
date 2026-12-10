@echo off
setlocal
set "PYTHONUTF8=1"
cd /d "%~dp0"
".venv\Scripts\python.exe" -m src.integrate
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pytest -q
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m src.experiments
if errorlevel 1 goto fail
echo Network built, tests passed, experiments saved.
pause
exit /b 0
:fail
echo Build failed. Check messages above.
pause
exit /b 1
