@echo off
title NUAM - Pruebas Unitarias e Integracion (pytest)
cd /d "%~dp0..\backend\backend"
.\.venv\Scripts\python.exe -m pytest -v
echo.
pause
