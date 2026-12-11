@echo off
setlocal
set "PYTHONUTF8=1"
cd /d "%~dp0"
if exist ".venv-build\Scripts\python.exe" (
 ".venv-build\Scripts\python.exe" -m src.windows_location
) else if exist ".venv\Scripts\python.exe" (
 ".venv\Scripts\python.exe" -m src.windows_location
) else (
 echo Existing project Python environment not found.
)
pause
