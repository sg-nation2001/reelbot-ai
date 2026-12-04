@echo off
setlocal
cd /d "%~dp0"
title REELBOT AI - One Click Update and Start
powershell.exe -NoProfile -ExecutionPolicy Bypass -File "%~dp0UPDATE_AND_START.ps1"
endlocal
