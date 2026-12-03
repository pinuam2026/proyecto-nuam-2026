@echo off
title NUAM - EJECUTOR DE PRUEBAS DE DEMOSTRACION
set PY=%~dp0..\backend\backend\.venv\Scripts\python.exe

echo Ejecutando todas las pruebas de demostracion...
"%PY%" "%~dp001_prueba_csv_mayor_a_1.py"
echo.
"%PY%" "%~dp002_prueba_carga_masiva_ok.py"
echo.
"%PY%" "%~dp003_prueba_carga_manual.py"
echo.
"%PY%" "%~dp004_prueba_carga_mixta.py"
echo.
"%PY%" "%~dp005_prueba_inmutabilidad_log.py"
echo.
"%PY%" "%~dp006_prueba_conversor_csv.py"
echo.
echo Pruebas finalizadas. Revisa la ventana de log en vivo o logs\nuam_sistema.log
pause
