@echo off
rem Prepares Kane County (Illinois) as a Level 1 road-risk area. About 20-60 minutes. Safe to run again.
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0kane-prepare.ps1"
echo.
pause
