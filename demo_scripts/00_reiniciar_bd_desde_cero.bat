@echo off
title NUAM - REINICIAR BASE DE DATOS DESDE CERO
echo ============================================================
echo   REINICIANDO BASE DE DATOS Y LOG PARA DEMO DESDE CERO
echo ============================================================
echo.
cd /d "%~dp0..\database"
docker compose down -v
docker compose up -d

echo Esperando 5 segundos a que PostgreSQL cargue 01-schema.sql y 02-seed-demo.sql...
timeout /t 5 /nobreak > nul

if exist "%~dp0..\logs\nuam_sistema.log" del /f /q "%~dp0..\logs\nuam_sistema.log"
type nul > "%~dp0..\logs\nuam_sistema.log"

docker exec nuam-db psql -U nuam -d nuam -c "SELECT count(*) AS calificaciones_iniciales FROM tributario.calificaciones_cabecera;"
echo.
echo Base de datos lista desde cero (6 registros demo iniciales).
pause
