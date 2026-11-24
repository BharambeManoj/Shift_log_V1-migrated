@echo off
title ShiftLog Pro - Test Runner
cd /d "%~dp0"
echo ========================================================
echo Running ShiftLog Pro Automated Test Suite (45 Tests)...
echo ========================================================
python -m pytest backend/tests -v
pause
