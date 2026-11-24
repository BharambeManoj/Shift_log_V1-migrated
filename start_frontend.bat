@echo off
title ShiftLog Pro - Frontend Server (Port 5173)
cd /d "%~dp0\frontend"
echo ========================================================
echo Starting ShiftLog Pro React Frontend...
echo App URL: http://localhost:5173
echo ========================================================
npm run dev
pause
