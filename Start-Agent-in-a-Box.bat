@echo off
setlocal
cd /d "%~dp0"

echo Working directory:
echo   %CD%
echo.

if not exist "%~dp0run.py" (
  echo ERROR: run.py not found next to this .bat
  pause
  exit /b 1
)

where python >nul 2>&1
if errorlevel 1 (
  echo ERROR: Python not on PATH
  pause
  exit /b 1
)

if not exist "%~dp0.venv\Scripts\python.exe" (
  echo Creating virtual environment...
  python -m venv "%~dp0.venv"
  call "%~dp0.venv\Scripts\activate.bat"
  python -m pip install -U pip
  pip install -r "%~dp0requirements.txt"
) else (
  call "%~dp0.venv\Scripts\activate.bat"
)

echo Starting Agent in a Box...
python "%~dp0run.py"
echo.
pause
