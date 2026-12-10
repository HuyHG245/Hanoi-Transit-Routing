@echo off
setlocal
set "PYTHONUTF8=1"
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" goto checkvenv
set "BASEPY=%LOCALAPPDATA%\Python\pythoncore-3.12-64\python.exe"
if exist "%BASEPY%" goto create
py -3.12 -c "import sys; assert sys.version_info[:2] == (3,12)" >nul 2>&1
if errorlevel 1 goto manual
py -3.12 -m venv .venv
if errorlevel 1 goto fail
goto checkvenv
:manual
set "BASEPY="
set /p "BASEPY=Enter full path to Python 3.12 python.exe: "
set "BASEPY=%BASEPY:"=%"
if not exist "%BASEPY%" goto fail
:create
"%BASEPY%" -c "import sys; assert sys.version_info[:2] == (3,12)"
if errorlevel 1 goto fail
"%BASEPY%" -m venv .venv
if errorlevel 1 goto fail
:checkvenv
".venv\Scripts\python.exe" -c "import sys; assert sys.version_info[:2] == (3,12) and sys.prefix != sys.base_prefix"
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip --isolated install --upgrade pip
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pip --isolated install -r requirements.txt
if errorlevel 1 goto fail
".venv\Scripts\python.exe" check_environment.py
if errorlevel 1 goto fail
".venv\Scripts\python.exe" -m pytest -q
if errorlevel 1 goto fail
echo Step 1 setup completed.
pause
exit /b 0
:fail
echo Setup failed. No system PATH changes were made. Check Python 3.12 or the existing .venv.
pause
exit /b 1
