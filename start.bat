@echo off
cd /d "%~dp0"
echo Starting GigBid...
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" run.py
) else (
  python run.py
  if errorlevel 1 py run.py
)
pause
