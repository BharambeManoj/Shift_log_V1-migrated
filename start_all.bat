@echo off
title ShiftLog Pro - Application Launcher
cd /d "%~dp0"
echo ========================================================
echo Launching ShiftLog Pro (Backend + Frontend)...
echo ========================================================
start "ShiftLog Pro - Backend API" cmd /c "start_backend.bat"
timeout /t 3 /nobreak >nul
start "ShiftLog Pro - Frontend" cmd /c "start_frontend.bat"
timeout /t 2 /nobreak >nul
start http://localhost:5173
echo.
echo ========================================================
echo ShiftLog Pro launched successfully!
echo Backend:  http://127.0.0.1:8000
echo Frontend: http://localhost:5173
echo ========================================================
timeout /t 5 >nul
