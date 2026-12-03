@echo off
title NUAM - Consola PostgreSQL
docker start nuam-db > nul 2>&1
docker exec -it nuam-db psql -U nuam -d nuam
pause
