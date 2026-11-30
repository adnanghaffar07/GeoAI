@echo off
rem Double-click: Fayetteville bus routes (tests, download, load, Level 1 report). See arkansas-bus-routes.ps1.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0arkansas-bus-routes.ps1"
echo.
pause
