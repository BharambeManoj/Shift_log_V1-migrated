@echo off
title ShiftLog Pro - Install Offline Python Dependencies
echo ========================================================
echo Installing Python Dependencies from Offline Wheels Bundle...
echo (NO INTERNET REQUIRED)
echo ========================================================
cd /d "%~dp0"
python -m pip install --no-index --find-links=offline_bundle\python_packages -r backend\requirements.txt
if %ERRORLEVEL% EQU 0 (
    echo.
    echo ========================================================
    echo SUCCESS: All Python dependencies installed successfully!
    echo ========================================================
) else (
    echo.
    echo ========================================================
    echo ERROR: Installation failed. Ensure Python 3.12 is added to PATH.
    echo ========================================================
)
pause
