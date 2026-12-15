@echo off
rem Switches the sample data from San Francisco to Naperville, Little Rock and Fayetteville, then fills the history.
rem Optional: demo-switch-areas.bat 2026-11-01
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0demo-switch-areas.ps1" %1
echo.
pause
