@echo off
title NUAM - DOCKER + TUNEL CLOUDFLARE
cd /d "%~dp0.."

echo [1/3] Construyendo y levantando contenedores (db, backend, frontend, nginx, cloudflared)...
docker compose up -d --build

echo [2/3] Esperando 8 segundos a que Cloudflare genere la URL publica...
timeout /t 8 /nobreak > nul

echo [3/3] URL publica generada por Cloudflare Tunnel:
docker logs nuam-tunnel 2>&1 | findstr "trycloudflare.com"

echo.
echo Tambien puedes entrar localmente en: http://localhost:8080
pause
