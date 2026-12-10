@echo off
setlocal
set "PYTHONUTF8=1"
cd /d "%~dp0"
if exist ".venv-build\Scripts\python.exe" goto check
if exist ".venv\Scripts\python.exe" (
 ".venv\Scripts\python.exe" -m venv .venv-build
 if errorlevel 1 goto fail
 goto check
)
if exist "%LOCALAPPDATA%\Python\pythoncore-3.12-64\python.exe" (
 "%LOCALAPPDATA%\Python\pythoncore-3.12-64\python.exe" -m venv .venv-build
 if errorlevel 1 goto fail
 goto check
)
py -3.12 -m venv .venv-build
if errorlevel 1 goto fail
:check
".venv-build\Scripts\python.exe" -c "import sys,struct; assert sys.version_info[:2]==(3,12) and struct.calcsize('P')==8 and sys.prefix!=sys.base_prefix"
if errorlevel 1 goto fail
".venv-build\Scripts\python.exe" -m pip --isolated install -r requirements-build.txt
if errorlevel 1 goto fail
".venv-build\Scripts\python.exe" -m pytest -q
if errorlevel 1 goto fail
".venv-build\Scripts\python.exe" packaging\build_windows.py %*
if errorlevel 1 goto fail
echo Build and packaged self-test completed. See release folder.
pause
exit /b 0
:fail
echo Windows build failed. Review the output above. Existing .venv was not changed.
pause
exit /b 1
