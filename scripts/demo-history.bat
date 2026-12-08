@echo off
rem Adds daily sample history from 1 Nov 2026 so the dashboard is full. Optional: demo-history.bat 2026-10-15
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0demo-history.ps1" %1
echo.
pause
