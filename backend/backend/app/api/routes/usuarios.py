# rutas de consulta de usuarios e instrumentos

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import obtener_contexto_usuario
from app.models.core import Instrumento, Rol, Usuario

router = APIRouter(prefix="/usuarios", tags=["Usuarios"])


@router.get("/")
def listar_usuarios(ctx: dict = Depends(obtener_contexto_usuario), db: Session = Depends(get_db)):
    # paso 1: listar usuarios de la corredora actual
    filas = (
        db.query(Usuario, Rol)
        .join(Rol, Usuario.rol_id == Rol.id)
        .filter(Usuario.corredora_id == ctx["corredora_id"])
        .all()
    )
    return {
        "items": [
            {
                "id": str(u.id),
                "nombre_completo": u.nombre_completo,
                "correo": u.correo,
                "rol": r.nombre,
                "mfa_habilitado": u.mfa_habilitado,
                "activo": u.activo,
            }
            for u, r in filas
        ]
    }


@router.get("/instrumentos")
def listar_instrumentos(db: Session = Depends(get_db)):
    items = db.query(Instrumento).filter(Instrumento.activo.is_(True)).order_by(Instrumento.nemo).all()
    return {
        "items": [
            {"id": i.id, "nemo": i.nemo, "razon_social": i.razon_social_emisor, "mercado": i.mercado}
            for i in items
        ]
    }
