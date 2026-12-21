@echo off
rem Spreads the downloaded photos over all sample projects and days. Slow; safe to stop and run again.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0photos-fill.ps1" %*
echo.
pause
