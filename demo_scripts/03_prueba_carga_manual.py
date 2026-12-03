# script de demo 03: simula carga manual completa
# paso 1: calcula factores desde montos en pesos; paso 2: guarda la calificacion manual

import json
import random
import httpx

API = "http://localhost:4000/api/v1"


def main():
    print("=== PRUEBA 03: CALCULO POR MONTOS + CARGA MANUAL ===")
    montos = {
        "factor_08": "500000",
        "factor_09": "300000",
        "factor_11": "200000",
    }
    r_calc = httpx.post(f"{API}/calculos/factores", json={"valores": montos}, timeout=15.0)
    print("calculo de factores (status):", r_calc.status_code)
    datos_calc = r_calc.json()
    print(json.dumps(datos_calc, indent=2, ensure_ascii=False))

    sec = random.randint(500000, 999999)
    r_manual = httpx.post(
        f"{API}/calificaciones/",
        json={
            "instrumento": "LTAM",
            "fecha_pago": "2025-10-15",
            "descripcion": "DIVIDENDO CARGA MANUAL DEMO",
            "secuencia": sec,
            "tipo_certificado": "CERT_70",
            "factores": datos_calc["factores"],
        },
        timeout=15.0,
    )
    print("guardado manual (status):", r_manual.status_code)
    print(json.dumps(r_manual.json(), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
