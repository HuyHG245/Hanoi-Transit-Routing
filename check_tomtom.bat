@echo off
setlocal
set "PYTHONUTF8=1"
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Project virtual environment is missing.
 pause
 exit /b 1
)
if not exist ".env" if not defined TOMTOM_API_KEY (
 echo Create .env in the project root first, then add TOMTOM_API_KEY.
 pause
 exit /b 1
)
chcp 65001 >nul
".venv\Scripts\python.exe" -X utf8 -m src.traffic_diagnostics
set "RESULT=%ERRORLEVEL%"
echo Report: outputs\tomtom_check.json
pause
exit /b %RESULT%
