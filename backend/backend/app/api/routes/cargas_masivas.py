# rutas de carga masiva csv y conversor de pdf/txt a csv limpio

from uuid import UUID

from fastapi import APIRouter, Depends, File, Form, HTTPException, Response, UploadFile
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.security import obtener_contexto_usuario, requerir_roles
from app.models.auditoria import LoteCarga
from app.services.carga_masiva import procesar_carga_csv
from app.services.conversor_csv import convertir_archivo_a_csv_nuam

router = APIRouter(prefix="/cargas-masivas", tags=["Cargas masivas"])


@router.post("/")
def cargar_archivo(
    archivo: UploadFile = File(...),
    tipo_carga: str = Form("FACTORES"),
    tipo_certificado: str = Form("CERT_70"),
    ctx: dict = Depends(requerir_roles("OPERADOR_CORREDORA", "ADMIN_SISTEMA")),
    db: Session = Depends(get_db),
):
    # paso 1: usar funcion sincronica (def) para que fastapi la corra en hilo aparte y no bloquee el login de otros operadores
    nombre = archivo.filename or "carga.csv"
    if not nombre.lower().endswith(".csv"):
        raise HTTPException(status_code=422, detail="el archivo debe tener extension .csv")

    contenido = archivo.file.read()
    try:
        resultado = procesar_carga_csv(
            db,
            contenido_bytes=contenido,
            nombre_archivo=nombre,
            tipo_carga=tipo_carga,
            tipo_certificado=tipo_certificado,
            corredora_id=ctx["corredora_id"],
            usuario_id=ctx["usuario_id"],
            ip=ctx["ip"],
            user_agent=ctx["user_agent"],
        )
        return resultado
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.post("/convertir-csv")
async def convertir_a_csv_limpio(archivo: UploadFile = File(...)):
    # paso 2: transformar pdf, txt o csv desordenado al formato oficial nuam y descargarlo
    nombre = archivo.filename or "documento"
    contenido = await archivo.read()
    try:
        csv_bytes = convertir_archivo_a_csv_nuam(contenido, nombre)
        return Response(
            content=csv_bytes,
            media_type="text/csv; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="nuam_limpio.csv"'},
        )
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"no se pudo convertir el archivo: {exc}") from exc


@router.get("/")
def listar_cargas(ctx: dict = Depends(obtener_contexto_usuario), db: Session = Depends(get_db)):
    lotes = (
        db.query(LoteCarga)
        .filter(LoteCarga.corredora_id == ctx["corredora_id"])
        .order_by(LoteCarga.iniciado_el.desc())
        .limit(50)
        .all()
    )
    return {
        "total": len(lotes),
        "items": [
            {
                "id": str(l.id),
                "nombre_archivo": l.nombre_archivo,
                "estado": l.estado,
                "total_filas": l.total_filas,
                "filas_procesadas": l.filas_procesadas,
                "filas_actualizadas": l.filas_actualizadas,
                "filas_erroneas": l.filas_erroneas,
                "iniciado_el": l.iniciado_el.isoformat() if l.iniciado_el else None,
            }
            for l in lotes
        ],
    }


@router.get("/{id}")
def buscar_carga(id: UUID, ctx: dict = Depends(obtener_contexto_usuario), db: Session = Depends(get_db)):
    lote = (
        db.query(LoteCarga)
        .filter(LoteCarga.id == id, LoteCarga.corredora_id == ctx["corredora_id"])
        .first()
    )
    if lote is None:
        raise HTTPException(status_code=404, detail="lote no encontrado")
    return {
        "id": str(lote.id),
        "nombre_archivo": lote.nombre_archivo,
        "hash_sha256": lote.hash_sha256,
        "estado": lote.estado,
        "total_filas": lote.total_filas,
        "filas_procesadas": lote.filas_procesadas,
        "filas_actualizadas": lote.filas_actualizadas,
        "filas_erroneas": lote.filas_erroneas,
        "errores_detalle": lote.errores_detalle,
    }


@router.get("/{id}/errores")
def consultar_errores(id: UUID, ctx: dict = Depends(obtener_contexto_usuario), db: Session = Depends(get_db)):
    lote = (
        db.query(LoteCarga)
        .filter(LoteCarga.id == id, LoteCarga.corredora_id == ctx["corredora_id"])
        .first()
    )
    if lote is None:
        raise HTTPException(status_code=404, detail="lote no encontrado")
    return {"id": str(lote.id), "errores": lote.errores_detalle}
