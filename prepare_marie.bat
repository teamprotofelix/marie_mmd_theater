@echo off
cd /d "%~dp0"
if "%~1"=="" (
  echo Drag the Marie_Profile ZIP, tools/data.js or MARIE_3D.html onto this file.
  set /p "SRC=Source file full path: "
) else (
  set "SRC=%~1"
)
set "SRC=%SRC:"=%"
if not exist "%SRC%" (
  echo Source file not found.
  pause
  exit /b 1
)
python tools\build_assets.py "%SRC%"
if errorlevel 1 (
  echo Conversion failed. Check the source file and Python installation.
  pause
  exit /b 1
)
echo Conversion complete. Launch start.bat to test the original model.
pause
