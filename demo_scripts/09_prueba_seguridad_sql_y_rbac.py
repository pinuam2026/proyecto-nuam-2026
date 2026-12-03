# matias kindermann (qa): prueba cp-04 (inyeccion sql) y cp-07 (control de acceso rbac 403)
# verifica que la api de engelberth y la bd de victor bloqueen ataques y roles sin permiso

import json
import httpx

API = "http://localhost:4000/api/v1"


def obtener_token(correo: str, password: str) -> str:
    r1 = httpx.post(f"{API}/auth/login", json={"correo": correo, "password": password}, timeout=10.0)
    d1 = r1.json()
    if d1.get("mfa_requerido"):
        r2 = httpx.post(
            f"{API}/auth/mfa/verify",
            json={"mfa_token": d1["mfa_token"], "codigo_mfa": "123456"},
            timeout=10.0,
        )
        return r2.json()["access_token"]
    return d1["access_token"]


def main():
    print("=== PRUEBA CP-04: PREVENCION DE INYECCION SQL ===")
    payload_sqli = "' OR 1=1 --"
    r_sqli = httpx.get(f"{API}/calificaciones/", params={"origen": payload_sqli}, timeout=10.0)
    print("intento sqli en filtro origen:", payload_sqli)
    print("status http:", r_sqli.status_code, "| items devueltos:", r_sqli.json().get("total"))

    print("\n=== PRUEBA CP-07: CONTROL DE ACCESO RBAC (AUDITOR NO PUEDE CREAR) ===")
    token_auditor = obtener_token("auditor@demo.test", "NuamDemo2025!")
    r_rbac = httpx.post(
        f"{API}/calificaciones/",
        headers={"Authorization": f"Bearer {token_auditor}"},
        json={
            "instrumento": "COPEC",
            "fecha_pago": "2025-11-01",
            "descripcion": "INTENTO SIN PERMISO",
            "secuencia": 999888,
            "factores": {"factor_08": "1.00000000"},
        },
        timeout=10.0,
    )
    print("status http esperado 403 -> obtenido:", r_rbac.status_code)
    print(json.dumps(r_rbac.json(), indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
