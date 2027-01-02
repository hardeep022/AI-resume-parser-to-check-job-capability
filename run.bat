@echo off
title AI Resume Parser - Launcher
color 0A

:: Ensure working directory is the script folder
cd /d "%~dp0"

echo ============================================================
echo      AI Resume Parser and Candidate Matching System
echo                  Built by Hardeep
echo ============================================================
echo.

:: 1. Detect Python or Py launcher
set "PYTHON_CMD="

python --version >nul 2>&1
if %errorlevel% equ 0 (
    set "PYTHON_CMD=python"
) else (
    py --version >nul 2>&1
    if %errorlevel% equ 0 (
        set "PYTHON_CMD=py"
    )
)

if not defined PYTHON_CMD (
    color 0C
    echo ============================================================
    echo [ERROR] Python is not installed or not found in system PATH!
    echo ============================================================
    echo 1. Download Python 3.10+ from: https://www.python.org/downloads/
    echo 2. Important: Check the box "Add Python to PATH" during install.
    echo ============================================================
    echo.
    pause
    exit /b 1
)

for /f "delims=" %%v in ('%PYTHON_CMD% --version') do set "PY_VER=%%v"
echo [*] Python detected: %PY_VER%
echo.

:: 2. Ensure uploads directory exists
if not exist "uploads" (
    echo [*] Creating 'uploads' directory...
    mkdir uploads
)

:: 3. Install required packages using python -m pip
echo [*] Checking required dependencies (requirements.txt)...
%PYTHON_CMD% -m pip install -r requirements.txt --quiet
if %errorlevel% neq 0 (
    echo [*] Running standard package installation...
    %PYTHON_CMD% -m pip install -r requirements.txt
)
echo [OK] All dependencies verified.
echo.

:: 4. Display URLs and schedule browser launch
echo ============================================================
echo   Application is starting!
echo.
echo   Local Address:  http://127.0.0.1:5000/
echo   Local Address:  http://localhost:5000/
echo.
echo   Opening your default web browser...
echo   (Press Ctrl+C in this terminal window to stop the server)
echo ============================================================
echo.

:: Launch browser after 2-second delay to give Flask time to bind
start "" cmd /c "timeout /t 2 /nobreak >nul & start http://127.0.0.1:5000/"

:: 5. Run Flask application
%PYTHON_CMD% app.py

:: If the server ever exits, pause so the user can see any error messages
echo.
echo Server has stopped.
pause
