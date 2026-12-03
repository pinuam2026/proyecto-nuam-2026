# motor puro de calculo y validacion de factores tributarios (f8 a f37)
# no depende de la base de datos para poder probarlo directo con pytest

from decimal import Decimal, ROUND_HALF_UP

PRECISION_8 = Decimal("0.00000001")
LIMITE_SUMA_BASE = Decimal("1.00000000")
CAMPOS_BASE = [f"factor_{n:02d}" for n in range(8, 20)]
CAMPOS_TODOS = [f"factor_{n:02d}" for n in range(8, 38)]


def _a_decimal(valor: object) -> Decimal:
    # paso 1: convertir texto o numero a decimal aceptando coma o punto
    if valor is None or valor == "":
        return Decimal("0")
    texto = str(valor).strip().replace(",", ".")
    return Decimal(texto)


def validar_suma_factores(factores: dict[str, object]) -> tuple[bool, Decimal, str]:
    # paso 2: revisar que ningun factor sea negativo y que f8..f19 sumen <= 1
    suma_base = Decimal("0")
    for campo in CAMPOS_TODOS:
        val = _a_decimal(factores.get(campo, 0))
        if val < Decimal("0"):
            return False, suma_base, f"el {campo} no puede ser negativo"
        if campo in CAMPOS_BASE:
            suma_base += val

    suma_base = suma_base.quantize(PRECISION_8, rounding=ROUND_HALF_UP)
    if suma_base > LIMITE_SUMA_BASE:
        return (
            False,
            suma_base,
            f"la suma de factores f8 a f19 es {suma_base} y supera el limite de 1.00000000",
        )
    return True, suma_base, "suma valida"


def calcular_factores_desde_montos(montos: dict[str, object]) -> dict:
    # paso 3: sumar montos base (f8 a f19)
    montos_dec = {campo: _a_decimal(montos.get(campo, 0)) for campo in CAMPOS_TODOS}
    for campo, val in montos_dec.items():
        if val < Decimal("0"):
            raise ValueError(f"el monto de {campo} no puede ser negativo")

    total_base = sum(montos_dec[c] for c in CAMPOS_BASE)
    if total_base <= Decimal("0"):
        raise ValueError("la suma de montos base (f8 a f19) debe ser mayor a cero")

    # paso 4: dividir cada monto por el total base con 8 decimales exactos
    factores = {}
    for campo in CAMPOS_TODOS:
        proporcion = (montos_dec[campo] / total_base).quantize(PRECISION_8, rounding=ROUND_HALF_UP)
        factores[campo] = proporcion

    valido, suma_base, mensaje = validar_suma_factores(factores)
    return {
        "total_base": total_base.quantize(Decimal("0.0001"), rounding=ROUND_HALF_UP),
        "suma_factores_base": suma_base,
        "valido": valido,
        "mensaje": mensaje,
        "factores": {k: str(v) for k, v in factores.items()},
    }
