# Sistema de Gestión de Calificaciones Tributarias — nuam

Proyecto integrado que une **Frontend (Next.js 16.5.0 / React 19.3.1)**, **Backend (FastAPI / Python)** y **Base de Datos (PostgreSQL 15 en Docker)** para la gestión, cálculo y carga masiva de calificaciones tributarias (factores F8 a F37 a 8 decimales) con auditoría inmutable (Ley 21.663).

## Estructura del proyecto

- `database/`: Docker Compose y scripts SQL (`01-schema.sql`, `02-seed-demo.sql`).
- `backend/backend/`: API REST en FastAPI, motor de cálculo, carga masiva CSV, conversor a CSV limpio, seguridad JWT/MFA/RBAC y pruebas `pytest`.
- `frontend/nuam-frontend/`: Interfaz web en Next.js conectada al backend.
- `demo_scripts/`: Scripts de demostración (CSV > 1, carga masiva, carga mixta, carga manual, prueba de inmutabilidad de auditoría, conversor CSV y monitor de log en vivo en CMD).
- `PLAN_PRUEBAS_Y_AJUSTES.md`: Plan de pruebas, resultados reales y registro de ajustes respecto a entregas anteriores.

## Arranque rápido

1. Levantar todo (BD + Log en vivo + Backend `:4000` + Frontend `:3000`):
   ```bat
   demo_scripts\iniciar_todo_demo.bat
   ```
2. Ejecutar las pruebas automatizadas:
   ```bat
   demo_scripts\ejecutar_todas_las_demos.bat
   ```
