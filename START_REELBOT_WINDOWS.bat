@echo off
setlocal
cd /d "%~dp0"
title REELBOT AI Setup and Launcher

echo.
echo ==========================================
echo          REELBOT AI - WINDOWS
echo ==========================================
echo.

where py >nul 2>nul
if errorlevel 1 (
  where python >nul 2>nul
  if errorlevel 1 (
    echo Python was not found.
    echo Install Python 3.11 or newer from https://www.python.org/downloads/
    echo During installation, enable "Add python.exe to PATH".
    echo Then run this file again.
    pause
    exit /b 1
  )
  set "PYTHON=python"
) else (
  set "PYTHON=py -3"
)

echo Checking Python version...
%PYTHON% --version
if errorlevel 1 (
  echo Could not start Python. Please install Python 3.11 or newer.
  pause
  exit /b 1
)

if not exist ".venv\Scripts\python.exe" (
  echo Creating an isolated project environment...
  %PYTHON% -m venv .venv
  if errorlevel 1 goto failed
)

echo Installing or updating required packages...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed

echo.
echo Starting REELBOT AI...
echo When the server is ready, open http://127.0.0.1:8000/
echo Keep this window open. Press Ctrl+C to stop the server.
echo.
".venv\Scripts\python.exe" -m uvicorn reelbot.api:app --host 127.0.0.1 --port 8000
goto end

:failed
echo.
echo Setup failed. Copy the error shown above and send it to ChatGPT.
pause
exit /b 1

:end
pause
endlocal
