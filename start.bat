@echo off
rem Double-click this file to open Tea Scraper.
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo The .venv folder is missing. Follow the Setup steps in README.md first.
  pause
  exit /b 1
)
".venv\Scripts\python.exe" -m dashboard.app
pause
