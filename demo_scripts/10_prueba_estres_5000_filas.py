# matias kindermann (qa): prueba cp-08 / rnf-04 de estres con 5.000 filas
# mide el tiempo real de carga masiva de 5.000 calificaciones y busqueda en grilla

import csv
import io
import json
import time
import httpx

API = "http://localhost:4000/api/v1"
TOTAL_FILAS = 5000


def generar_csv_5000() -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";", lineterminator="\n")
    w.writerow(["instrumento", "fecha_pago", "descripcion", "secuencia", "tipo_certificado", "f08", "f09", "f11"])
    nemos = ["COPEC", "CHILE", "LTAM", "ACME", "BCOAND"]
    for i in range(1, TOTAL_FILAS + 1):
        nemo = nemos[i % len(nemos)]
        w.writerow([nemo, "2025-11-20", f"ESTRES FILA {i}", 700000 + i, "CERT_70", "0.50000000", "0.30000000", "0.20000000"])
    return buf.getvalue().encode("utf-8")


def main():
    print(f"=== PRUEBA CP-08 / RNF-04: CARGA MASIVA DE {TOTAL_FILAS} FILAS ===")
    contenido = generar_csv_5000()
    print(f"tamano csv generado: {len(contenido) / 1024:.1f} KB")

    t0 = time.perf_counter()
    res = httpx.post(
        f"{API}/cargas-masivas/",
        files={"archivo": ("estres_5000_filas.csv", contenido, "text/csv")},
        data={"tipo_carga": "FACTORES", "tipo_certificado": "CERT_70"},
        timeout=60.0,
    )
    t_carga = time.perf_counter() - t0
    print(f"tiempo carga masiva 5.000 filas: {t_carga:.2f} segundos (status {res.status_code})")
    print(json.dumps(res.json(), indent=2, ensure_ascii=False))

    t1 = time.perf_counter()
    r_grid = httpx.get(f"{API}/calificaciones/", timeout=30.0)
    t_busqueda = time.perf_counter() - t1
    print(f"\ntiempo busqueda en grilla: {t_busqueda:.2f} segundos (total={r_grid.json().get('total')})")


if __name__ == "__main__":
    main()
