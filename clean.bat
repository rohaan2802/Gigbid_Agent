@echo off
cd /d "%~dp0"
echo Cleaning temporary / regeneratable files...
python scripts\clean_temp.py %*
if errorlevel 1 py scripts\clean_temp.py %*
echo.
pause
