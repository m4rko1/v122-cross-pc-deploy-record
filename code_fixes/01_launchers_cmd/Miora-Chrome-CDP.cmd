@echo off
setlocal EnableExtensions DisableDelayedExpansion
rem Optional launcher for page-channel fallback only (keeps Miora-Chrome.cmd untouched).
rem Starts the dedicated independent profile with loopback CDP 9222 so miora_cdp_page_runner.py can attach.
rem Never use this on your daily Chrome profile. Login and consent remain manual/user-confirmed.
set "browser="
if exist "%ProgramFiles%\Google\Chrome\Application\chrome.exe" set "browser=%ProgramFiles%\Google\Chrome\Application\chrome.exe"
if not defined browser if exist "%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe" set "browser=%ProgramFiles(x86)%\Google\Chrome\Application\chrome.exe"
if not defined browser if exist "%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe" set "browser=%LOCALAPPDATA%\Google\Chrome\Application\chrome.exe"
if not defined browser if exist "E:\Èí¼þ\Chrome\App\chrome.exe" set "browser=E:\Èí¼þ\Chrome\App\chrome.exe"
if not defined browser goto unavailable
if not defined LOCALAPPDATA goto unavailable
set "profile=%LOCALAPPDATA%\FivePortMCP\MioraManualChrome"
if /i "%~1"=="--check" (
  echo Chrome found: %browser% (Check only, not started)
  exit /b 0
)
start "" "%browser%" "--user-data-dir=%profile%" "--remote-debugging-port=9222" "--remote-debugging-address=127.0.0.1" --new-window "https://miora.design/"
exit /b %errorlevel%
:unavailable
echo Google Chrome or LOCALAPPDATA unavailable. No browser opened.
exit /b 1
