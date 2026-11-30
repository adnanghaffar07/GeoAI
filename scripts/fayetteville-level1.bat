@echo off
rem Double-click: Fayetteville bus routes + pavement scores (tests, download, load, Level 1 report). See fayetteville-level1.ps1.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0fayetteville-level1.ps1"
echo.
pause
