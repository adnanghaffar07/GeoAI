@echo off
rem Double-click: add the 11 county sample projects (Kane + 10 Illinois counties) with road risk on. See demo-add-counties.ps1.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0demo-add-counties.ps1"
echo.
pause
