@echo off
rem Moves the organization files from Backblaze to the GeoInfraLens AI storage. Add -Finish to switch over after the copy.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0storage-move.ps1" %*
echo.
pause
