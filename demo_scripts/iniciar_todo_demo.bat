@echo off
title NUAM - INICIADOR COMPLETO DE DEMOSTRACION
echo [1/4] Levantando base de datos PostgreSQL en Docker...
cd /d "%~dp0..\database"
docker compose up -d

echo [2/4] Abriendo ventana CMD con el log en vivo...
start "NUAM - LOG EN VIVO" cmd /c "%~dp0ver_log_en_vivo.bat"

echo [3/4] Iniciando Backend FastAPI en puerto 4000...
start "NUAM - BACKEND (4000)" cmd /k "cd /d %~dp0..\backend\backend && .\.venv\Scripts\python.exe -m uvicorn app.main:app --host 0.0.0.0 --port 4000"

echo [4/4] Iniciando Frontend Next.js en puerto 3000...
start "NUAM - FRONTEND (3000)" cmd /k "cd /d %~dp0..\frontend\nuam-frontend && npm run dev"

echo.
echo Todo iniciado:
echo  - Frontend: http://localhost:3000
echo  - Backend:  http://localhost:4000/docs
echo  - Base DB:  localhost:5433 (nuam)
pause
