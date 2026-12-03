# script de demo 05: intenta modificar y borrar registros de auditoria.trazabilidad
# demuestra que el trigger de postgresql bloquea cualquier alteracion y deja advertencia en el log

from datetime import datetime
from pathlib import Path
import psycopg

DSN = "postgresql://nuam:nuam_dev@localhost:5433/nuam"
LOG_FILE = Path(__file__).resolve().parents[1] / "logs" / "nuam_sistema.log"


def escribir_alerta_log(mensaje: str):
    LOG_FILE.parent.mkdir(parents=True, exist_ok=True)
    fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    linea = f"{fecha} | CRITICAL | nuam.seguridad | {mensaje}\n"
    with open(LOG_FILE, "a", encoding="utf-8") as f:
        f.write(linea)


def main():
    print("=== PRUEBA 05: INTENTO DE ALTERACION DE LOG INMUTABLE ===")
    with psycopg.connect(DSN) as conn:
        with conn.cursor() as cur:
            # paso 1: intentar hacer update sobre auditoria.trazabilidad
            try:
                cur.execute("UPDATE auditoria.trazabilidad SET operacion = 'DELETE' WHERE id = 1;")
                conn.commit()
                print("ERROR: se permitio modificar la auditoria")
            except Exception as exc:
                conn.rollback()
                msg = f"INTENTO_ALTERACION_UPDATE_BLOQUEADO | detalle={str(exc).splitlines()[0]}"
                print("ADVERTENCIA CAPTURADA (UPDATE):", msg)
                escribir_alerta_log(msg)

            # paso 2: intentar hacer delete sobre auditoria.trazabilidad
            try:
                cur.execute("DELETE FROM auditoria.trazabilidad WHERE id = 1;")
                conn.commit()
                print("ERROR: se permitio borrar la auditoria")
            except Exception as exc:
                conn.rollback()
                msg = f"INTENTO_ALTERACION_DELETE_BLOQUEADO | detalle={str(exc).splitlines()[0]}"
                print("ADVERTENCIA CAPTURADA (DELETE):", msg)
                escribir_alerta_log(msg)


if __name__ == "__main__":
    main()
