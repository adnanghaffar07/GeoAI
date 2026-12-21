@echo off
rem Checks the organization storage: one write, read and delete, with the exact answer.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0storage-check.ps1"
echo.
pause
