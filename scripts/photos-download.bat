@echo off
rem Downloads free road photos (RDD2022) for the sample projects. About 1.7 GB.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0photos-download.ps1" %*
echo.
pause
