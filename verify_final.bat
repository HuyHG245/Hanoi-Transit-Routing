@echo off
setlocal
set "PYTHONUTF8=1"
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" goto missing
if not exist outputs mkdir outputs
set "PY=.venv\Scripts\python.exe"
set "LOG=outputs\final_acceptance.log"
> "%LOG%" echo Hanoi Transit Routing final automated acceptance
"%PY%" --version >> "%LOG%" 2>&1
"%PY%" -X utf8 -m src.integrate >> "%LOG%" 2>&1
if errorlevel 1 goto fail
"%PY%" -X utf8 -m pytest -q >> "%LOG%" 2>&1
if errorlevel 1 goto fail
where node >nul 2>&1
if errorlevel 1 goto skipnode
for %%f in (tests\*.cjs) do (
 node "%%f" >> "%LOG%" 2>&1
 if errorlevel 1 goto fail
)
goto tomtom
:skipnode
echo Node not installed; JS checks skipped. >> "%LOG%"
:tomtom
"%PY%" -X utf8 -m src.traffic_diagnostics >> "%LOG%" 2>&1
if errorlevel 1 goto fail
>> "%LOG%" echo Automated acceptance passed. Browser and field checks still required.
type "%LOG%"
echo Reports: %LOG% and outputs\tomtom_check.json
pause
exit /b 0
:fail
type "%LOG%"
echo Acceptance failed. Send %LOG% and any generated API report.
pause
exit /b 1
:missing
echo Existing project .venv not found.
pause
exit /b 1
