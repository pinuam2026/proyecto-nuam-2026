# script de demo 02: carga masiva exitosa de multiples filas validas
# verifica que todas las filas se guarden en postgresql y generen auditoria

import json
from pathlib import Path
import httpx

API = "http://localhost:4000/api/v1"
ARCHIVO = Path(__file__).parent / "datos" / "csv_carga_masiva_ok.csv"


def main():
    print("=== PRUEBA 02: CARGA MASIVA EXITOSA ===")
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
