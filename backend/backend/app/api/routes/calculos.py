# rutas del motor de calculo y validacion de factores tributarios

from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.core.logger import log
from app.services.calculo_factores import calcular_factores_desde_montos, validar_suma_factores

router = APIRouter(prefix="/calculos", tags=["Calculos tributarios"])


class FactoresPayload(BaseModel):
    valores: dict[str, object]


@router.post("/factores")
def calcular_factores(body: FactoresPayload):
    # paso 1: calcular factores desde montos usando el motor puro
    try:
        resultado = calcular_factores_desde_montos(body.valores)
        log.info("CALCULO_MONTOS | total_base=%s suma=%s", resultado["total_base"], resultado["suma_factores_base"])
        return {
            "total_base": str(resultado["total_base"]),
            "suma_factores_base": str(resultado["suma_factores_base"]),
            "valido": resultado["valido"],
            "mensaje": resultado["mensaje"],
            "factores": resultado["factores"],
        }
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/validar")
def validar_factores(body: FactoresPayload):
    # paso 2: validar que la suma de f8 a f19 no supere 1.00000000
    valido, suma, mensaje = validar_suma_factores(body.valores)
    return {
        "valido": valido,
        "suma_factores_base": str(suma),
        "mensaje": mensaje,
    }
