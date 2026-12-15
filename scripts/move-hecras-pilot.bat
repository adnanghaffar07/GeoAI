@echo off
rem Moves the HEC-RAS pilot out of the GeoInfraLens repo into its own folder on the Desktop.
rem Run once, then delete this file.
set "SRC=%~dp0..\pilots\hecras-flood"
set "DST=%USERPROFILE%\Desktop\HEC-RAS Flood Pilot"

if not exist "%SRC%" (
  echo Nothing to move: %SRC% not found.
  pause
  exit /b 1
)
if exist "%DST%" (
  echo Target folder already exists: %DST%
  echo Stopping so nothing is overwritten.
  pause
  exit /b 1
)

robocopy "%SRC%" "%DST%" /E /MOVE /XD __pycache__ /NFL /NDL /NJH
if errorlevel 8 (
  echo Move failed.
  pause
  exit /b 1
)

rem remove the now-empty pilots folder from the repo
rmdir /s /q "%~dp0..\pilots"

echo.
echo Done. The HEC-RAS pilot now lives in:
echo   %DST%
echo GeoInfraLens AI no longer contains it.
pause
