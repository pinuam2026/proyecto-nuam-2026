# script de demo 04: carga masiva mixta con filas buenas y filas malas
# demuestra que las filas validas se guardan y las malas se rechazan con detalle

import json
from pathlib import Path
import httpx

API = "http://localhost:4000/api/v1"
ARCHIVO = Path(__file__).parent / "datos" / "csv_carga_mixta.csv"


def main():
    print("=== PRUEBA 04: CARGA MASIVA MIXTA (FILAS BUENAS + FILAS MALAS) ===")
    with open(ARCHIVO, "rb") as f:
        res = httpx.post(
            f"{API}/cargas-masivas/",
            files={"archivo": (ARCHIVO.name, f, "text/csv")},
            data={"tipo_carga": "FACTORES", "tipo_certificado": "CERT_70"},
            timeout=15.0,
        )
    print("status http:", res.status_code)
    print(json.dumps(res.json(), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
