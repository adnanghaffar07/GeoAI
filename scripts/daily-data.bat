@echo off
rem Adds one full day of data (1000+ photos with findings, reviews, inspections) to the application. Run once a day.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0daily-data.ps1" %*
echo.
pause
