@echo off
rem Double-click: step-by-step check of ARDOT traffic and pavement layers (see ardot-data-check.ps1).
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0ardot-data-check.ps1"
echo.
pause
