@echo off
rem Shows where the disk space goes: photos, previews, the 10,000-photo folder, AI model files, databases, Docker.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0storage-report.ps1"
echo.
pause
