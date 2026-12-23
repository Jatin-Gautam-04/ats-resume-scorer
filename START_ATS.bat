@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv311\Scripts\python.exe" (
    echo ERROR: .venv311 Python environment is missing. Follow README.md setup.
    pause
    exit /b 1
)
"%~dp0.venv311\Scripts\python.exe" "%~dp0scripts\start_local.py" %*
if errorlevel 1 pause
