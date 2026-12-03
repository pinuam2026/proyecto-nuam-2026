# ruta de chequeo de estado del servidor y conexion a base de datos

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.core.database import get_db

router = APIRouter(tags=["Salud"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    # paso 1: probar consulta simple en postgresql para confirmar que responde
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "conectada"}
