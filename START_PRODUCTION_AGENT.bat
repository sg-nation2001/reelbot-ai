@echo off
setlocal
cd /d "%~dp0"
title REELBOT AI - 100 Shorts Production Agent
if not exist ".venv\Scripts\python.exe" (
  echo Run START_REELBOT_WINDOWS.bat once first to install dependencies.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m reelbot.production_agent init
if errorlevel 1 goto failed
echo.
echo Starting the local production agent. Keep this PC awake and online.
echo Stop with Ctrl+C. Check Automation dashboard for the agent heartbeat.
".venv\Scripts\python.exe" -m reelbot.production_agent run
goto end
:failed
echo Production agent initialization failed. Check the error above.
:end
pause
endlocal
