@echo off
title ShiftLog Pro - Backend API Server (Port 8000)
cd /d "%~dp0"
echo ========================================================
echo Starting ShiftLog Pro Backend API Server...
echo API Health: http://127.0.0.1:8000/api/health
echo API Docs:   http://127.0.0.1:8000/docs
echo ========================================================
python -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
pause
