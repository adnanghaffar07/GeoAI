@echo off
rem Use this if demo-switch-areas.bat stopped half way (for example the photo storage was off).
rem Removes the half-built new sample projects, then does all 3 steps again.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0demo-switch-areas.ps1" -StartOver
echo.
pause
