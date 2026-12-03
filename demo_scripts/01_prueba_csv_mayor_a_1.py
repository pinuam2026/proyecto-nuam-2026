# matias kindermann (scrum master / qa): prueba 01 para verificar que la api de engelberth rechaza un csv con suma > 1 sin guardarlo en la bd de victor

import json
from pathlib import Path
import httpx

API = "http://localhost:4000/api/v1"
ARCHIVO = Path(__file__).parent / "datos" / "csv_suma_mayor_1.csv"


def main():
    print("=== PRUEBA 01: CSV CON SUMA DE FACTORES > 1 ===")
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
