@echo off
rem Double-click: Little Rock bus routes (tests, download, load, Level 1 report). See little-rock-level1.ps1.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0little-rock-level1.ps1"
echo.
pause
