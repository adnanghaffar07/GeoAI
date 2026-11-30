@echo off
rem Double-click: step-by-step check of pothole / 311 data for Arkansas cities (see arkansas-data-check.ps1).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0arkansas-data-check.ps1"
echo.
pause
