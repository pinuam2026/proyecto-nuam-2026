# matias kindermann (qa): prueba extrema rnf-04 de 100.000 filas en menos de 1 minuto
import csv
import io
import time
import httpx

API = "http://localhost:4000/api/v1"
TOTAL_FILAS = 100000


def generar_csv_100k() -> bytes:
    buf = io.StringIO()
    w = csv.writer(buf, delimiter=";", lineterminator="\n")
    w.writerow(["instrumento", "fecha_pago", "descripcion", "secuencia", "tipo_certificado", "f08", "f09", "f11"])
    nemos = ["COPEC", "CHILE", "LTAM", "ACME", "BCOAND"]
    for i in range(1, TOTAL_FILAS + 1):
        w.writerow([nemos[i % 5], "2025-12-01", f"ESTRES 100K #{i}", 800000 + i, "CERT_70", "0.50000000", "0.30000000", "0.20000000"])
    return buf.getvalue().encode("utf-8")


def main():
    print(f"=== PRUEBA RNF-04 EXTREMA: {TOTAL_FILAS} FILAS (< 60 SEGUNDOS) ===")
    contenido = generar_csv_100k()
    print(f"tamano csv generado: {len(contenido) / (1024 * 1024):.2f} MB")
    t0 = time.perf_counter()
    res = httpx.post(
        f"{API}/cargas-masivas/",
        files={"archivo": ("estres_100000_filas.csv", contenido, "text/csv")},
        data={"tipo_carga": "FACTORES", "tipo_certificado": "CERT_70"},
        timeout=180.0,
    )
    t_total = time.perf_counter() - t0
    print(f"tiempo total 100.000 filas: {t_total:.2f} segundos (status {res.status_code})")
    print(res.json())


if __name__ == "__main__":
    main()
