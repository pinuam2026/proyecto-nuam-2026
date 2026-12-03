# rutas de reportes y resumen ejecutivo de la corredora

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import obtener_contexto_usuario
from app.models.auditoria import LoteCarga, Trazabilidad
from app.models.tributario import CalificacionCabecera

router = APIRouter(prefix="/reportes", tags=["Reportes"])


@router.get("/resumen")
def resumen_general(ctx: dict = Depends(obtener_contexto_usuario), db: Session = Depends(get_db)):
    # paso 1: contar calificaciones activas, lotes y eventos de auditoria
    total_calif = (
        db.query(CalificacionCabecera)
        .filter(
            CalificacionCabecera.corredora_id == ctx["corredora_id"],
            CalificacionCabecera.estado != "ANULADA",
        )
        .count()
    )
    total_lotes = db.query(LoteCarga).filter(LoteCarga.corredora_id == ctx["corredora_id"]).count()
    total_auditoria = db.query(Trazabilidad).filter(Trazabilidad.corredora_id == ctx["corredora_id"]).count()
    return {
        "calificaciones_activas": total_calif,
        "lotes_carga": total_lotes,
        "eventos_auditoria": total_auditoria,
    }
