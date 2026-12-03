# nuam - Sistema de Gestion de Calificaciones Tributarias (Entrega 3: Integracion Completa)

Bienvenidos al repositorio oficial de nuestro Proyecto Integrado en INACAP: **Sistema de Gestion de Calificaciones Tributarias para corredoras de bolsa (nuam)**.

En las entregas anteriores (Entrega 1 y Entrega 2) definimos los requerimientos, la arquitectura 4+1, el modelo de datos y los prototipos visuales. En esta **Tercera Entrega** es donde construimos e integramos realmente las tres capas del sistema funcionando de punta a punta: **Frontend en Next.js**, **Backend en FastAPI** y **Base de Datos PostgreSQL 15 en Docker**, junto con las pruebas automatizadas y el tunel de exposicion mediante Nginx y Cloudflare.

Este README funciona como nuestro **diario de trabajo de la Entrega 3**, detallando el rol y aporte real de cada integrante del equipo, las decisiones tecnicas tomadas, las capturas del sistema funcionando y los pasos para levantarlo.

---

## Equipo de Trabajo y Responsabilidades (Entrega 3)

| Integrante | Rol en el Proyecto | Que construyo e integro en esta entrega |
| :--- | :--- | :--- |
| **Ignacio Moraga** | Frontend Developer y UX | Construccion de las pantallas del mantenedor, ingreso manual, calculo por montos, modificacion, carga masiva, resultado de lotes y visor de auditoria en Next.js 16.5.0 / React 19.3.1, conectadas mediante `src/lib/api.ts` al backend. Actualizacion de dependencias con `0 vulnerabilities` en `npm audit`. |
| **Engelberth Retamal** | Backend Developer | Implementacion de la API REST en FastAPI (`app/api/routes/`), motor de calculo de factores F8 a F37 con precision de 8 decimales (`Decimal`), procesador de carga masiva CSV fila por fila, conversor de archivos PDF/TXT a CSV limpio, autenticacion PBKDF2/JWT/MFA con bloqueo tras 5 intentos fallidos, cabeceras de seguridad HTTP y sistema de logs en vivo. |
| **Victor Aguilera** | Base de Datos e Infraestructura Docker | Diseno y despliegue de PostgreSQL 15 en Docker (`database/sql/01-schema.sql` y `02-seed-demo.sql`) con esquemas `core`, `tributario` y `auditoria`, restriccion `CHECK` de suma <= 1 y trigger WORM de inmutabilidad. Configuracion de `docker-compose.yml` unificado, `Dockerfile`s, proxy inverso `nginx` y tunel `cloudflared`. |
| **Matias Kindermann** | Scrum Master y QA | Coordinacion del equipo bajo metodologia hibrida, ejecucion de pruebas unitarias y de integracion (`pytest`: 10/10 aprobadas), creacion de la bateria de scripts de demostracion en `demo_scripts/` (CSV > 1, carga masiva, carga mixta, carga manual, conversor CSV e intento de alteracion del log inmutable) y validacion de resultados contra los compromisos con el cliente. |

---

## Diario de Trabajo: Paso a Paso de la Integracion

### Paso 1 - Base de Datos en Docker (`Victor Aguilera`)
Se levanto el contenedor PostgreSQL 15 (`nuam-db`) en el puerto `5433` con los tres esquemas definidos en la Entrega 2:
- `core`: corredoras (aislamiento multitenancy), roles, usuarios e instrumentos bursatiles.
- `tributario`: eventos de capital, calificaciones cabecera y factores mensuales (`NUMERIC(10,8)` con `chk_suma_factores_base <= 1.00000000`).
- `auditoria`: registro de lotes de carga masiva (`lotes_carga`) y bitacora inmutable (`trazabilidad`) protegida por el trigger `trg_inmutabilidad_auditoria`, que rechaza cualquier `UPDATE` o `DELETE` cumpliendo la Ley 21.663.

Adicionalmente se incorporo `02-seed-demo.sql` con datos sinteticos de demostracion (corredoras, usuarios de prueba, instrumentos y calificaciones iniciales).

### Paso 2 - Logica de Negocio y API REST (`Engelberth Retamal`)
Se implemento la capa de servicios (`app/services/`) y se conectaron las rutas reales en `app/api/routes/`:
- `calculo_factores.py`: motor matematico puro sin dependencia de base de datos; calcula F8 a F37 a 8 decimales y valida que F8-F19 no superen `1.00000000`.
- `carga_masiva.py`: procesa archivos `.csv` fila por fila calculando su hash SHA-256; si una fila tiene error (por ejemplo suma > 1 o fecha invalida), la rechaza con su detalle sin botar las filas validas del mismo lote.
- `conversor_csv.py`: nueva funcionalidad que permite subir archivos `.pdf` o `.txt` desordenados al endpoint `POST /api/v1/cargas-masivas/convertir-csv` y descargar un `nuam_limpio.csv` listo para cargar.
- `security.py` y `logger.py`: hashing PBKDF2-SHA256, tokens JWT HS256, verificacion MFA, control por roles (RBAC), bloqueo tras 5 intentos fallidos, cabeceras HTTP seguras y registro simultaneo en consola y archivo `logs/nuam_sistema.log`.

### Paso 3 - Conexion Frontend y Seguridad de Dependencias (`Ignacio Moraga`)
Se reemplazaron los datos estaticos iniciales por llamadas reales al backend mediante `src/lib/api.ts`:
- El Mantenedor consulta, filtra y anula calificaciones directamente en PostgreSQL.
- El flujo de Ingreso -> Montos -> Factores calcula en el servidor y persiste con validacion en vivo.
- La pantalla de Carga Masiva incluye previsualizacion previa, subida al servidor y el boton **Convertir PDF/TXT a CSV limpio** con descarga automatica.
- Se agrego la pestana **Auditoria WORM** para inspeccionar los eventos registrados en `auditoria.trazabilidad`.
- Se actualizaron `next` a la version `16.5.0` y `react` / `react-dom` a `19.3.1`, logrando **0 vulnerabilidades** en `npm audit`.

### Paso 4 - Pruebas QA y Scripts de Demostracion (`Matias Kindermann`)
Se prepararon las pruebas unitarias/integracion y la carpeta `demo_scripts/` para validar y demostrar cada requisito prometido:
- `pytest -v`: 10 de 10 pruebas aprobadas (motor matematico, rechazo suma > 1, conversor CSV, modelos/repositorios, healthcheck, cabeceras HTTP, login + MFA y bloqueo por 5 intentos).
- `01_prueba_csv_mayor_a_1.py`: valida el rechazo de un CSV cuya suma F8-F19 es `1.15000000`.
- `02_prueba_carga_masiva_ok.py`: valida una carga masiva exitosa de multiples instrumentos.
- `03_prueba_carga_manual.py`: simula calculo por montos y guardado manual.
- `04_prueba_carga_mixta.py`: prueba un CSV con 2 filas validas y 2 invalidas, demostrando persistencia parcial controlada y reporte de errores.
- `05_prueba_inmutabilidad_log.py`: intenta ejecutar `UPDATE` y `DELETE` sobre `auditoria.trazabilidad`, capturando el bloqueo del trigger y registrando alertas `CRITICAL` en el log.
- `06_prueba_conversor_csv.py`: valida la conversion de texto desordenado a CSV limpio.
- `ver_log_en_vivo.bat`: abre una ventana CMD dedicada mostrando el log del sistema en tiempo real.

---

## Capturas del Sistema en Funcionamiento

### 1. Mantenedor principal conectado a PostgreSQL
![Mantenedor principal](capturas/01_mantenedor.png)

### 2. Calculo de factores por montos (precision de 8 decimales)
![Calculo por montos](capturas/02_calculo_montos.png)

### 3. Carga masiva CSV y conversor a CSV limpio
![Carga masiva CSV](capturas/03_carga_masiva.png)

### 4. Visor de bitacora de auditoria inmutable (Ley 21.663)
![Auditoria WORM](capturas/04_auditoria_worm.png)

---

## Ajustes respecto a los Informes Anteriores (E1 / E2)

1. **Backend FastAPI en lugar de Express (Node.js):** Se utilizo Python con FastAPI y SQLAlchemy 2 para aprovechar el tipo nativo `Decimal` en calculos tributarios a 8 decimales sin errores de coma flotante.
2. **Conversor a CSV limpio (nueva funcionalidad):** Se agrego un conversor de archivos `.pdf` / `.txt` a `.csv` estandarizado para facilitar al usuario la preparacion del archivo antes de la carga masiva.
3. **Visor de Auditoria y Monitor CMD en vivo:** Se sumo una vista de solo lectura en el frontend y un monitor de logs en tiempo real para facilitar las demostraciones de trazabilidad.
4. **Nginx + Cloudflare Quick Tunnel en Docker:** Se empaqueto toda la solucion en un unico `docker-compose.yml` para que cualquier evaluador pueda levantar Frontend, Backend y Base de Datos con un solo comando.

---

## Como Ejecutar el Proyecto

### Opcion 1: Todo en Docker con Nginx y Tunel Cloudflare (recomendado para evaluacion)

```powershell
git clone https://github.com/pinuam2026/proyecto-nuam-2026.git
cd proyecto-nuam-2026
docker compose up -d --build
```

Para ver la URL publica HTTPS generada automaticamente por Cloudflare Tunnel:

```powershell
docker logs nuam-tunnel
```

Tambien queda disponible localmente en `http://localhost:8080`.

### Opcion 2: Modo desarrollo local (Windows)

1. Iniciar Base de Datos, Backend (`:4000`), Frontend (`:3000`) y ventana CMD con el log en vivo:
   ```bat
   demo_scripts\iniciar_todo_demo.bat
   ```
2. Ejecutar todas las pruebas de demostracion:
   ```bat
   demo_scripts\ejecutar_todas_las_demos.bat
   ```
3. Ejecutar la suite `pytest`:
   ```powershell
   cd backend\backend
   .\.venv\Scripts\python.exe -m pytest -v
   ```
