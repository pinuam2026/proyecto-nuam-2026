# matias kindermann (qa) junto a engelberth: pruebas unitarias del motor de calculo, conversor csv y seguridad de la api
from decimal import Decimal
from fastapi.testclient import TestClient

from app.main import app
from app.services.calculo_factores import calcular_factores_desde_montos, validar_suma_factores
from app.services.conversor_csv import convertir_archivo_a_csv_nuam


def test_motor_calcula_factores_con_8_decimales():
    res = calcular_factores_desde_montos({"factor_08": "500", "factor_09": "300", "factor_11": "200"})
    assert res["valido"] is True
    assert res["factores"]["factor_08"] == "0.50000000"
    assert res["factores"]["factor_09"] == "0.30000000"
    assert res["factores"]["factor_11"] == "0.20000000"
    assert Decimal(res["suma_factores_base"]) == Decimal("1.00000000")


def test_validador_rechaza_suma_mayor_a_uno():
    valido, suma, msg = validar_suma_factores({"factor_08": "0.6", "factor_09": "0.5"})
    assert valido is False
    assert suma == Decimal("1.10000000")
    assert "supera el limite" in msg


def test_conversor_archivo_desordenado_a_csv_limpio():
    contenido = b"COPEC  2025-09-10  DIVIDENDO_TXT  300001  CERT_70  0.5  0.5\n"
    salida = convertir_archivo_a_csv_nuam(contenido, "ejemplo.txt").decode("utf-8-sig")
    lineas = salida.splitlines()
    assert lineas[0].startswith("instrumento;fecha_pago;descripcion;secuencia;tipo_certificado;f08")
    assert lineas[1].startswith("COPEC;2025-09-10;DIVIDENDO_TXT;300001;CERT_70;0.5;0.5;")


def test_api_health_y_cabeceras_seguridad():
    cliente = TestClient(app)
    res = cliente.get("/health")
    assert res.status_code == 200
    assert res.json()["database"] == "conectada"
    assert res.headers.get("x-content-type-options") == "nosniff"
    assert res.headers.get("x-frame-options") == "DENY"


def test_api_calculos_y_rechazo_suma_mayor_uno():
    cliente = TestClient(app)
    r_ok = cliente.post("/api/v1/calculos/factores", json={"valores": {"factor_08": "100", "factor_09": "100"}})
    assert r_ok.status_code == 200
    assert r_ok.json()["factores"]["factor_08"] == "0.50000000"

    r_mal = cliente.post("/api/v1/calculos/validar", json={"valores": {"factor_08": "0.9", "factor_09": "0.2"}})
    assert r_mal.status_code == 200
    assert r_mal.json()["valido"] is False


def test_api_login_mfa_y_bloqueo_5_intentos():
    cliente = TestClient(app)
    # login valido con mfa
    r_login = cliente.post("/api/v1/auth/login", json={"correo": "operador@demo.test", "password": "NuamDemo2025!"})
    assert r_login.status_code == 200
    assert r_login.json()["mfa_requerido"] is True

    # verificar mfa
    r_mfa = cliente.post("/api/v1/auth/mfa/verify", json={"mfa_token": r_login.json()["mfa_token"], "codigo_mfa": "123456"})
    assert r_mfa.status_code == 200
    assert "access_token" in r_mfa.json()

    # 5 intentos fallidos deben bloquear
    for i in range(5):
        r_fail = cliente.post("/api/v1/auth/login", json={"correo": "bloqueo@demo.test", "password": "mala"})
        assert r_fail.status_code == 401
    r_locked = cliente.post("/api/v1/auth/login", json={"correo": "bloqueo@demo.test", "password": "mala"})
    assert r_locked.status_code == 429
