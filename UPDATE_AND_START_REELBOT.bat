@echo off
setlocal
cd /d "%~dp0"
title REELBOT AI - One Click Update and Start
echo.
echo ==========================================
echo     REELBOT AI - ONE CLICK UPDATE
echo ==========================================
echo.

where git >nul 2>nul
if errorlevel 1 (
  echo Git for Windows is required.
  pause
  exit /b 1
)

echo Updating project from GitHub...
git pull --ff-only
if errorlevel 1 (
  echo Update failed. Please check the Git message above.
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo Creating Python environment...
  py -3 -m venv .venv
  if errorlevel 1 (
    echo Python 3.11 or newer is required. Install it with Add to PATH enabled.
    pause
    exit /b 1
  )
)

echo Checking dependencies...
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 (
  echo Dependency installation failed.
  pause
  exit /b 1
)

netstat -ano | findstr /R /C:":8001 .*LISTENING" >nul
if not errorlevel 1 (
  echo REELBOT already has a server listening on port 8001.
  echo Opening the updated local dashboard.
  start "" "http://127.0.0.1:8001/"
  echo If the page does not refresh, press Ctrl+F5 in your browser.
  exit /b 0
)

echo Starting REELBOT AI...
start "" "http://127.0.0.1:8001/"
".venv\Scripts\python.exe" -m uvicorn reelbot.api:app --reload --host 127.0.0.1 --port 8001
pause
endlocal
