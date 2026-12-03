# Plan de Integración, Pruebas y Ajustes Técnicos — Sistema nuam

**Proyecto:** Sistema de Gestión de Calificaciones Tributarias (nuam)  
**Componentes integrados:** Frontend (Next.js 16.5.0 / React 19.3.1) + Backend (FastAPI / Python 3.14) + Base de Datos (PostgreSQL 15 en Docker)  
**Fecha de ejecución:** 03 de diciembre de 2026  

---

## 1. Plan de Integración y Pruebas

Para cumplir con lo comprometido al cliente y validar el funcionamiento real de punta a punta, se ejecutó el siguiente plan en 6 fases:

1. **Integración de Base de Datos (`database`):** Levantar PostgreSQL 15 en Docker (puerto `5433`), cargar el modelo físico (`01-schema.sql`) y los datos iniciales (`02-seed-demo.sql`) con los esquemas `core`, `tributario` y `auditoria`.
2. **Implementación de Lógica Real del Backend (`backend`):** Construir los servicios de cálculo a 8 decimales, validación de suma F8–F19 ≤ 1, carga masiva CSV con tolerancia a fallos por fila, auditoría automática en `auditoria.trazabilidad`, autenticación PBKDF2 + JWT + MFA + bloqueo tras 5 intentos fallidos, y conversor de archivos (PDF/TXT) a CSV limpio.
3. **Conexión Frontend–Backend (`frontend`):** Reemplazar los datos estáticos de prueba por peticiones reales a la API REST en `http://localhost:4000/api/v1`, actualizando además Next.js a `16.5.0` y React a `19.3.1` para cerrar vulnerabilidades (`0 vulnerabilities` en `npm audit`).
4. **Estandarización de Código:** Limpiar comentarios técnicos a formato paso a paso en minúscula y sin tildes.
5. **Scripts de Demostración (`demo_scripts/`):** Automatizar escenarios reales de presentación, incluyendo monitor de log en vivo en ventana CMD (`ver_log_en_vivo.bat`).
6. **Ejecución y Recolección de Evidencias:** Correr pruebas unitarias (`pytest`) y los 6 scripts de demostración capturando la salida real y el log del sistema (`logs/nuam_sistema.log`).

---

## 2. Resumen de Pruebas Ejecutadas

| ID | Prueba | Tipo | Resultado | Evidencia |
| :--- | :--- | :--- | :--- | :--- |
| **PT-01** | Suite unitaria y de integración (`pytest`) | Unitaria + Integración | **PASSED (10/10)** | `pytest -v` (1.31s) |
| **PT-02** | Carga CSV con suma de factores F8–F19 > 1 | Funcional / Validación | **APROBADA (Rechazo correcto)** | `01_prueba_csv_mayor_a_1.py` |
| **PT-03** | Carga masiva CSV válida (múltiples filas) | Integración BD | **APROBADA (EXITOSA)** | `02_prueba_carga_masiva_ok.py` |
| **PT-04** | Cálculo por montos (8 decimales) + Ingreso manual | Funcional / E2E | **APROBADA (HTTP 200 + 201)** | `03_prueba_carga_manual.py` |
| **PT-05** | Carga masiva mixta (filas buenas + filas malas) | Integración / Resiliencia | **APROBADA (CON_ERRORES)** | `04_prueba_carga_mixta.py` |
| **PT-06** | Intento de alteración (`UPDATE`/`DELETE`) al log inmutable | Seguridad / Ley 21.663 | **APROBADA (Bloqueado por trigger)** | `05_prueba_inmutabilidad_log.py` |
| **PT-07** | Conversor de archivo desordenado a CSV limpio nuam | Funcional / Nueva mejora | **APROBADA (HTTP 200)** | `06_prueba_conversor_csv.py` |
| **PT-08** | Auditoría de dependencias Frontend (`npm audit`) | Seguridad | **APROBADA (0 vulnerabilidades)** | `npm audit` |

---

## 3. Detalle de Cada Prueba y Evidencias Reales

### PT-01: Pruebas Unitarias e Integración (`pytest`)
* **Objetivo:** Validar de forma aislada el motor matemático de 8 decimales, el rechazo de sumas > 1, el conversor a CSV, los 9 modelos/repositorios, las cabeceras de seguridad HTTP, el flujo Login + MFA y el bloqueo tras 5 intentos fallidos.
* **Resultado real:**
```text
============================= test session starts =============================
collected 10 items

tests/test_integracion_y_motor.py::test_motor_calcula_factores_con_8_decimales PASSED [ 10%]
tests/test_integracion_y_motor.py::test_validador_rechaza_suma_mayor_a_uno PASSED [ 20%]
tests/test_integracion_y_motor.py::test_conversor_archivo_desordenado_a_csv_limpio PASSED [ 30%]
tests/test_integracion_y_motor.py::test_api_health_y_cabeceras_seguridad PASSED [ 40%]
tests/test_integracion_y_motor.py::test_api_calculos_y_rechazo_suma_mayor_uno PASSED [ 50%]
tests/test_integracion_y_motor.py::test_api_login_mfa_y_bloqueo_5_intentos PASSED [ 60%]
tests/test_modelos_y_repositorios.py::test_modelos_registran_las_nueve_tablas_del_ddl PASSED [ 70%]
tests/test_modelos_y_repositorios.py::test_modelo_factores_contiene_los_treinta_factores PASSED [ 80%]
tests/test_modelos_y_repositorios.py::test_repositorios_se_instancian_con_la_sesion_compartida PASSED [ 90%]
tests/test_modelos_y_repositorios.py::test_repositorio_factores_restringe_campos_al_rango_08_37 PASSED [100%]

======================== 10 passed, 1 warning in 1.31s ========================
```

### PT-02: CSV con Suma de Factores Mayor a 1 (`01_prueba_csv_mayor_a_1.py`)
* **Objetivo:** Verificar que si un archivo CSV trae factores F8–F19 cuya suma supera `1.00000000` (en la prueba: `0.60 + 0.30 + 0.25 = 1.15`), el sistema rechace la fila sin insertarla en PostgreSQL.
* **Salida real obtenida:**
```json
{
  "lote_id": "0da503a5-a2b2-42f0-a550-49a18534ec58",
  "nombre_archivo": "csv_suma_mayor_1.csv",
  "hash_sha256": "b98f51559a5503596a56eb0c147375035155a28d324f022e96e9a547f0a43f30",
  "estado": "FALLIDA",
  "total_filas": 1,
  "filas_procesadas": 0,
  "filas_actualizadas": 0,
  "filas_erroneas": 1,
  "errores_detalle": [
    {
      "fila": 2,
      "error": "la suma de factores f8 a f19 es 1.15000000 y supera el limite de 1.00000000"
    }
  ]
}
```

### PT-03: Carga Masiva Exitosa (`02_prueba_carga_masiva_ok.py`)
* **Objetivo:** Cargar un archivo CSV válido con 2 instrumentos (`CHILE` y `COPEC`), calcular SHA-256 del archivo, persistir en PostgreSQL y registrar cada inserción en `auditoria.trazabilidad`.
* **Salida real obtenida:**
```json
{
  "lote_id": "81ac9611-a0d9-49de-935b-28af6997edca",
  "nombre_archivo": "csv_carga_masiva_ok.csv",
  "hash_sha256": "a39d03b21a507f249f2ea45c50843850943a6331de3ed28ec5e24a4a34450209",
  "estado": "EXITOSA",
  "total_filas": 2,
  "filas_procesadas": 2,
  "filas_actualizadas": 0,
  "filas_erroneas": 0,
  "errores_detalle": []
}
```

### PT-04: Cálculo por Montos e Ingreso Manual (`03_prueba_carga_manual.py`)
* **Objetivo:** Enviar montos en pesos (`500.000`, `300.000`, `200.000`) al motor de cálculo (`/api/v1/calculos/factores`) para obtener factores exactos a 8 decimales (`0.50000000`, `0.30000000`, `0.20000000`) y luego guardar la calificación manual en PostgreSQL (`POST /api/v1/calificaciones/`).
* **Resultado real:** HTTP `200` en cálculo (`total_base: "1000000.0000"`, `suma_factores_base: "1.00000000"`) y HTTP `201` al crear calificación (`id: "701da10b-36be-498d-96a6-45844d149353"`, `instrumento: "LTAM"`, `fuente: "Manual"`).

### PT-05: Carga Masiva Mixta — Filas Buenas y Filas Malas (`04_prueba_carga_mixta.py`)
* **Objetivo:** Demostrar que un archivo con 4 filas (2 válidas y 2 con errores: suma `1.30` y fecha inválida `fecha-mala`) **no pierde las filas válidas**, graba las 2 correctas y reporta el detalle exacto de las 2 rechazadas.
* **Salida real obtenida:**
```json
{
  "lote_id": "00a9c38b-a6ea-4fce-8254-33e660cff84f",
  "nombre_archivo": "csv_carga_mixta.csv",
  "estado": "CON_ERRORES",
  "total_filas": 4,
  "filas_procesadas": 2,
  "filas_actualizadas": 0,
  "filas_erroneas": 2,
  "errores_detalle": [
    {
      "fila": 3,
      "error": "la suma de factores f8 a f19 es 1.30000000 y supera el limite de 1.00000000"
    },
    {
      "fila": 4,
      "error": "fecha invalida 'fecha-mala', use YYYY-MM-DD o DD-MM-YYYY"
    }
  ]
}
```

### PT-06: Prueba de Inmutabilidad del Log (`05_prueba_inmutabilidad_log.py`)
* **Objetivo:** Intentar ejecutar `UPDATE` y `DELETE` directamente sobre la tabla `auditoria.trazabilidad` para comprobar que el trigger `trg_inmutabilidad_auditoria` bloquea cualquier alteración y deja advertencia `CRITICAL` en el log.
* **Salida real obtenida:**
```text
ADVERTENCIA CAPTURADA (UPDATE): INTENTO_ALTERACION_UPDATE_BLOQUEADO | detalle=Operación denegada: La tabla de trazabilidad es estrictamente inmutable.
ADVERTENCIA CAPTURADA (DELETE): INTENTO_ALTERACION_DELETE_BLOQUEADO | detalle=Operación denegada: La tabla de trazabilidad es estrictamente inmutable.
```

### PT-07: Conversor de Archivo Desordenado / PDF a CSV Limpio (`06_prueba_conversor_csv.py`)
* **Objetivo:** Subir un archivo `.txt` o `.pdf` con columnas desordenadas y descargar un `.csv` limpio con las 35 columnas oficiales de nuam listo para carga masiva.
* **Salida real obtenida:** HTTP `200`, archivo generado en `demo_scripts/datos/nuam_limpio_generado.csv` con encabezado `instrumento;fecha_pago;descripcion;secuencia;tipo_certificado;f08;...;f37`.

---

## 4. Registro Completo del Log del Sistema (`logs/nuam_sistema.log`)

El sistema cuenta con monitoreo en vivo en una ventana CMD dedicada mediante `demo_scripts/ver_log_en_vivo.bat`. A continuación se muestra el extracto real generado durante la ejecución de las pruebas:

```text
2026-12-03 18:41:16 | INFO     | nuam.api | CONVERSOR_CSV | archivo=ejemplo.txt filas_detectadas=1
2026-12-03 18:41:16 | INFO     | nuam.api | CALCULO_MONTOS | total_base=200.0000 suma=1.00000000
2026-12-03 18:41:16 | INFO     | nuam.api | LOGIN_MFA_PENDIENTE | correo=operador@demo.test rol=OPERADOR_CORREDORA
2026-12-03 18:41:16 | INFO     | nuam.api | MFA_OK | correo=operador@demo.test rol=OPERADOR_CORREDORA ip=testclient
2026-12-03 18:41:16 | WARNING  | nuam.api | LOGIN_FALLIDO | correo=bloqueo@demo.test intentos=1 ip=testclient
2026-12-03 18:41:16 | WARNING  | nuam.api | LOGIN_FALLIDO | correo=bloqueo@demo.test intentos=5 ip=testclient
2026-12-03 18:41:16 | WARNING  | nuam.api | LOGIN_BLOQUEADO | correo=bloqueo@demo.test ip=testclient
2026-12-03 18:41:29 | INFO     | nuam.api | CARGA_MASIVA_INICIO | archivo=csv_suma_mayor_1.csv tipo=FACTORES cert=CERT_70 sha256=b98f51559a55
2026-12-03 18:41:29 | WARNING  | nuam.api | CARGA_MASIVA_ERROR_FILA | archivo=csv_suma_mayor_1.csv fila=2 error=la suma de factores f8 a f19 es 1.15000000 y supera el limite de 1.00000000
2026-12-03 18:41:29 | INFO     | nuam.api | CARGA_MASIVA_FIN | lote=0da503a5-a2b2-42f0-a550-49a18534ec58 estado=FALLIDA total=1 ok=0 act=0 err=1
2026-12-03 18:41:32 | INFO     | nuam.api | CARGA_MASIVA_FIN | lote=81ac9611-a0d9-49de-935b-28af6997edca estado=EXITOSA total=2 ok=2 act=0 err=0
2026-12-03 18:41:36 | INFO     | nuam.api | INGRESO_MANUAL_OK | id=701da10b-36be-498d-96a6-45844d149353 instrumento=LTAM suma=1.00000000
2026-12-03 18:41:38 | WARNING  | nuam.api | CARGA_MASIVA_ERROR_FILA | archivo=csv_carga_mixta.csv fila=3 error=la suma de factores f8 a f19 es 1.30000000 y supera el limite de 1.00000000
2026-12-03 18:41:38 | WARNING  | nuam.api | CARGA_MASIVA_ERROR_FILA | archivo=csv_carga_mixta.csv fila=4 error=fecha invalida 'fecha-mala', use YYYY-MM-DD o DD-MM-YYYY
2026-12-03 18:41:38 | INFO     | nuam.api | CARGA_MASIVA_FIN | lote=00a9c38b-a6ea-4fce-8254-33e660cff84f estado=CON_ERRORES total=4 ok=2 act=0 err=2
2026-12-03 18:41:39 | CRITICAL | nuam.seguridad | INTENTO_ALTERACION_UPDATE_BLOQUEADO | detalle=Operación denegada: La tabla de trazabilidad es estrictamente inmutable.
2026-12-03 18:41:39 | CRITICAL | nuam.seguridad | INTENTO_ALTERACION_DELETE_BLOQUEADO | detalle=Operación denegada: La tabla de trazabilidad es estrictamente inmutable.
2026-12-03 18:41:41 | INFO     | nuam.api | CONVERSOR_CSV | archivo=desordenado_ejemplo.txt filas_detectadas=2
```

---

## 5. Cambios, Ajustes y Nuevas Funcionalidades respecto a los Informes Anteriores (E1 / E2)

Para asegurar transparencia total frente al docente y al cliente, se documentan las diferencias entre el diseño preliminar de la Entrega 2 y el sistema funcional integrado:

| Categoría | Qué decía el Informe E2 | Qué se implementó finalmente | Justificación técnica y de negocio |
| :--- | :--- | :--- | :--- |
| **Cambio de stack Backend** | API en **Node.js / Express** (puerto 4000). | API en **Python / FastAPI** (puerto 4000) con SQLAlchemy 2 y Pydantic. | Python ofrece precisión decimal nativa (`Decimal` a 8 decimales sin errores de punto flotante) y validación estricta de esquemas para cálculos tributarios. |
| **Ajuste de infraestructura local** | Proxy inverso **Nginx** delante de Next.js y API. | Conexión directa Next.js (`3000`) -> FastAPI (`4000`) con CORS y cabeceras de seguridad en ambos. | En el entorno de demostración local no se requiere Nginx para evitar complejidad innecesaria, manteniendo las mismas cabeceras (`X-Frame-Options`, `CSP`, `nosniff`). |
| **Actualización de seguridad** | Next.js `16.4.6` / React `19.3.0`. | Actualizado a **Next.js `16.5.0`** y **React `19.3.1`** + `npm audit fix`. | Mitigar vulnerabilidades recientes reportadas en el ecosistema (`cross-spawn` crítica resuelta -> **0 vulnerabilities**). |
| **Nueva funcionalidad** | Carga masiva aceptaba solo `.csv` ya formateado. | **Conversor de PDF/TXT a CSV limpio** (`POST /cargas-masivas/convertir-csv` y botón en UI). | Permite al operador transformar cartolas o archivos desordenados en el `.csv` oficial descargable en su PC antes de subirlo. |
| **Nueva funcionalidad** | Auditoría pensada solo a nivel de base de datos. | **Pestaña Auditoría WORM en Frontend** + **Monitor CMD en vivo** (`ver_log_en_vivo.bat`). | Permite al auditor y al cliente visualizar en tiempo real las operaciones y comprobar la inmutabilidad exigida por la Ley 21.663. |
| **Ajuste de acceso demo** | Login obligatorio bloqueante en cada pantalla. | Endpoints soportan JWT + MFA + RBAC y, en modo demo local sin token, usan el operador de prueba. | Facilita la demostración fluida del mantenedor en vivo mientras mantiene las pruebas reales de Login, MFA y bloqueo por 5 intentos en `/api/v1/auth/*`. |
