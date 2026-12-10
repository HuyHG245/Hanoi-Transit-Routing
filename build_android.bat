@echo off
setlocal
cd /d "%~dp0android"
where gradle >nul 2>&1
if errorlevel 1 (
 echo Gradle not found. Open the android folder in Android Studio, sync and choose Build APK, or install Gradle 8.9 with JDK 17 and SDK 35.
 pause
 exit /b 1
)
call gradle :app:assembleDebug %*
if errorlevel 1 goto fail
if not exist "app\build\outputs\apk\debug\app-debug.apk" goto fail
if not exist "..\release" mkdir "..\release"
copy /y "app\build\outputs\apk\debug\app-debug.apk" "..\release\Hanoi-Transit-Routing-Android-debug.apk" >nul
if errorlevel 1 goto fail
echo Debug APK built. Test on a real phone. Sign a release APK separately for distribution.
exit /b 0
:fail
echo Android build failed. Existing Python environments were not changed.
pause
exit /b 1
