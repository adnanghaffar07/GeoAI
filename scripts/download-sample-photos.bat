@echo off
rem Downloads free road photos from Wikimedia Commons into backend\sample-photos. See download-sample-photos.ps1.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0download-sample-photos.ps1"
echo.
pause
