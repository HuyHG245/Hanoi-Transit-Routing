@echo off
setlocal
set "PYTHONUTF8=1"
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" exit /b 1
 echo Stop the application before updating or rolling back.
 if "%~1"=="apply" goto apply
 if "%~1"=="--apply" goto apply
 if "%~1"=="rollback" goto rollback
 if "%~1"=="--rollback" goto rollback
 ".venv\Scripts\python.exe" -m src.transit_update
 exit /b %errorlevel%
:apply
 ".venv\Scripts\python.exe" -m pytest -q
 if errorlevel 1 exit /b 1
 ".venv\Scripts\python.exe" -m src.transit_update --apply
 exit /b %errorlevel%
:rollback
 ".venv\Scripts\python.exe" -m src.transit_update --rollback
 exit /b %errorlevel%
