@echo off
rem Analyses sample photos that have no analysis yet, then their reviews. Safe to run again.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0demo-repair.ps1"
echo.
pause
