@echo off
title NUAM - LOG DEL SISTEMA EN VIVO
color 0A
echo ============================================================
echo   NUAM - MONITOR DE LOG EN VIVO (CTRL+C PARA SALIR)
echo ============================================================
echo.
if not exist "%~dp0..\logs" mkdir "%~dp0..\logs"
if not exist "%~dp0..\logs\nuam_sistema.log" type nul > "%~dp0..\logs\nuam_sistema.log"
powershell -NoExit -Command "Get-Content -Path '%~dp0..\logs\nuam_sistema.log' -Wait -Tail 30"
