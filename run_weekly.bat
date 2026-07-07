@echo off
echo ===================================================
echo Project Health Reporting Agent - Weekly Batch Run
echo ===================================================

:: Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python is not installed or not in PATH.
    pause
    exit /b 1
)

:: Install/Upgrade dependencies
echo Installing dependencies...
pip install -r requirements.txt >nul
if %errorlevel% neq 0 (
    echo [ERROR] Failed to install dependencies.
    pause
    exit /b 1
)

:: Run agent
echo Running Agent...
python -m agent.main weekly-all

echo.
echo Done. Weekly reports are in outputs\weekly\
pause
