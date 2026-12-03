# rutas de consulta de auditoria forense (solo lectura)

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import obtener_contexto_usuario
from app.models.auditoria import Trazabilidad

router = APIRouter(prefix="/auditoria", tags=["Auditoria"])


@router.get("/")
def listar_registros(
    limite: int = 50,
    ctx: dict = Depends(obtener_contexto_usuario),
    db: Session = Depends(get_db),
):
    # paso 1: listar los eventos mas recientes de auditoria.trazabilidad
    filas = (
        db.query(Trazabilidad)
        .filter(Trazabilidad.corredora_id == ctx["corredora_id"])
        .order_by(Trazabilidad.fecha_evento.desc(), Trazabilidad.id.desc())
        .limit(min(limite, 200))
        .all()
    )
    return {
        "total": len(filas),
        "items": [
            {
                "id": f.id,
                "tabla_afectada": f.tabla_afectada,
                "registro_id": str(f.registro_id),
                "operacion": f.operacion,
                "valor_anterior": f.valor_anterior,
                "valor_nuevo": f.valor_nuevo,
                "direccion_ip": f.direccion_ip,
                "fecha_evento": f.fecha_evento.isoformat() if f.fecha_evento else None,
            }
            for f in filas
        ],
    }


@router.get("/{id}")
def buscar_registro(id: int, ctx: dict = Depends(obtener_contexto_usuario), db: Session = Depends(get_db)):
    fila = (
        db.query(Trazabilidad)
        .filter(Trazabilidad.id == id, Trazabilidad.corredora_id == ctx["corredora_id"])
        .first()
    )
    if fila is None:
        raise HTTPException(status_code=404, detail="registro de auditoria no encontrado")
    return {
        "id": fila.id,
        "tabla_afectada": fila.tabla_afectada,
        "registro_id": str(fila.registro_id),
        "operacion": fila.operacion,
        "valor_anterior": fila.valor_anterior,
        "valor_nuevo": fila.valor_nuevo,
        "direccion_ip": fila.direccion_ip,
        "fecha_evento": fila.fecha_evento.isoformat() if fila.fecha_evento else None,
    }
