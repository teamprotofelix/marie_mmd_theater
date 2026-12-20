@echo off
cd /d "%~dp0"
where python >nul 2>nul
if errorlevel 1 (
  echo Python not found. Install Python or use py -3 -m http.server 8765.
  pause
  exit /b 1
)
start "Marie Theater" cmd /c "timeout /t 2 /nobreak >nul & start http://127.0.0.1:8765/"
python -m http.server 8765 --bind 127.0.0.1
pause
