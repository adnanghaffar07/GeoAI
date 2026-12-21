@echo off
rem Copies the old files from Backblaze, empties what was copied, then analyses the photos without analysis. Run again after a stop.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0finish-storage.ps1" %*
echo.
pause
