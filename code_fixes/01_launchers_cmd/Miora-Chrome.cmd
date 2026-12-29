@echo off
setlocal EnableExtensions DisableDelayedExpansion
set "browser="
if exist "%ProgramFiles%\Google\Chrome\Application\chrome.exe" set "browser=%ProgramFiles%\Google\Chrome\Application\chrome.exe"
if not defined browser if exist "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe" set "browser=%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"
if not defined browser if exist "%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe" set "browser=%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"
if not defined browser if exist "E:\Èí¼þ\Chrome\App\chrome.exe" set "browser=E:\Èí¼þ\Chrome\App\chrome.exe"
if not defined browser goto unavailable
if not defined LOCALAPPDATA goto unavailable
set "profile=%LOCALAPPDATA%\FivePortMCP\MioraManualChrome"
if /i "%~1"=="--check" (
  echo Chrome found. Check only. Browser will NOT start.
  exit /b 0
)
start "" "%browser%" "--user-data-dir=%profile%" --new-window "https://miora.design/"
exit /b %errorlevel%
:unavailable
echo Google Chrome or LOCALAPPDATA unavailable. No browser opened.
if /i not "%~1"=="--check" pause
exit /b 1
