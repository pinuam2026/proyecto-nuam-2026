# engelberth: rutas crud del mantenedor para que ignacio las consuma desde nextjs
# cada cambio se guarda en la bd de victor y deja registro en auditoria para las pruebas de matias

from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.logger import log
from app.core.security import obtener_contexto_usuario, requerir_roles
from app.models.core import Instrumento
from app.models.tributario import CalificacionCabecera, EventoCapital, FactoresMensuales
from app.services.auditoria import registrar_evento_auditoria
from app.services.calculo_factores import CAMPOS_TODOS, validar_suma_factores

router = APIRouter(prefix="/calificaciones", tags=["Calificaciones tributarias"])


class CalificacionManualBody(BaseModel):
    instrumento: str
    fecha_pago: str
    descripcion: str
    secuencia: int
    tipo_certificado: str = "CERT_70"
    origen_datos: str = "INGRESO_MANUAL"
    factores: dict[str, object] = {}


class CalificacionEditarBody(BaseModel):
    descripcion: str | None = None
    estado: str | None = None
    motivo: str = "ajuste manual"
    factores: dict[str, object] | None = None


def _serializar_calificacion(
    calif: CalificacionCabecera,
    evento: EventoCapital,
    inst: Instrumento,
    fac: FactoresMensuales | None,
) -> dict:
    # paso 1: armar objeto listo para la grilla del frontend
    factores_dict = {}
    for c in CAMPOS_TODOS:
        val = getattr(fac, c, Decimal("0")) if fac else Decimal("0")
        factores_dict[c] = f"{Decimal(val):.8f}"

    fuente_ui = {
        "INGRESO_MANUAL": "Manual",
        "CARGA_MASIVA_CSV": "Archivo",
        "API_REST": "Sistema",
    }.get(calif.origen_datos, "Manual")
    origen_ui = "SISTEMA" if calif.origen_datos == "API_REST" else "CORREDOR"

    return {
        "id": str(calif.id),
        "ejercicio": evento.ejercicio_tributario,
        "instrumento": inst.nemo,
        "mercado": inst.mercado,
        "fechaPago": evento.fecha_pago.strftime("%d-%m-%Y"),
        "fechaPagoIso": evento.fecha_pago.isoformat(),
        "descripcion": evento.descripcion_evento or "",
        "secuencia": str(evento.secuencia_evento),
        "tipoCertificado": calif.tipo_certificado,
        "estado": calif.estado,
        "origen": origen_ui,
        "fuente": fuente_ui,
        "isfut": "S" if Decimal(factores_dict["factor_15"]) > 0 else "N",
        "creadoEl": calif.creado_el.isoformat() if calif.creado_el else "",
        "actualizadoEl": calif.actualizado_el.isoformat() if calif.actualizado_el else "",
        "factores": factores_dict,
    }


def _parsear_fecha(texto: str) -> date:
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(texto.strip(), fmt).date()
        except ValueError:
            continue
    raise ValueError(f"formato de fecha invalido: {texto}")


@router.get("/")
def listar_calificaciones(
    origen: str | None = Query(default=None),
    fuente: str | None = Query(default=None),
    ejercicio: int | None = Query(default=None),
    limite: int = Query(default=200, ge=1, le=1000),
    ctx: dict = Depends(obtener_contexto_usuario),
    db: Session = Depends(get_db),
):
    # paso 2: consultar calificaciones uniendo evento, instrumento y factores
    filas = (
        db.query(CalificacionCabecera, EventoCapital, Instrumento, FactoresMensuales)
        .join(EventoCapital, CalificacionCabecera.evento_id == EventoCapital.id)
        .join(Instrumento, EventoCapital.instrumento_id == Instrumento.id)
        .outerjoin(FactoresMensuales, FactoresMensuales.calificacion_id == CalificacionCabecera.id)
        .filter(
            CalificacionCabecera.corredora_id == ctx["corredora_id"],
            CalificacionCabecera.estado != "ANULADA",
        )
        .order_by(CalificacionCabecera.creado_el.desc())
        .limit(limite)
        .all()
    )

    items = [_serializar_calificacion(c, e, i, f) for c, e, i, f in filas]
    if origen and origen != "TODOS":
        items = [x for x in items if x["origen"] == origen]
    if fuente and fuente != "Todas":
        items = [x for x in items if x["fuente"] == fuente]
    if ejercicio:
        items = [x for x in items if x["ejercicio"] == ejercicio]

    return {"total": len(items), "items": items}


@router.get("/{id}")
def buscar_calificacion(id: UUID, ctx: dict = Depends(obtener_contexto_usuario), db: Session = Depends(get_db)):
    fila = (
        db.query(CalificacionCabecera, EventoCapital, Instrumento, FactoresMensuales)
        .join(EventoCapital, CalificacionCabecera.evento_id == EventoCapital.id)
        .join(Instrumento, EventoCapital.instrumento_id == Instrumento.id)
        .outerjoin(FactoresMensuales, FactoresMensuales.calificacion_id == CalificacionCabecera.id)
        .filter(CalificacionCabecera.id == id, CalificacionCabecera.corredora_id == ctx["corredora_id"])
        .first()
    )
    if fila is None:
        raise HTTPException(status_code=404, detail="calificacion no encontrada")
    return _serializar_calificacion(*fila)


@router.post("/", status_code=201)
def crear_calificacion(
    body: CalificacionManualBody,
    ctx: dict = Depends(requerir_roles("OPERADOR_CORREDORA", "ADMIN_SISTEMA")),
    db: Session = Depends(get_db),
):
    # paso 3: validar suma de factores f8 a f19 antes de tocar la base de datos
    valido, suma, mensaje = validar_suma_factores(body.factores)
    if not valido:
        log.warning("INGRESO_MANUAL_RECHAZADO | instrumento=%s error=%s", body.instrumento, mensaje)
        raise HTTPException(status_code=422, detail=mensaje)

    try:
        fecha_pago = _parsear_fecha(body.fecha_pago)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc

    nemo = body.instrumento.strip().upper()
    inst = db.query(Instrumento).filter(Instrumento.nemo == nemo).first()
    if inst is None:
        inst = Instrumento(
            nemo=nemo,
            razon_social_emisor=f"{nemo} S.A.",
            rut_emisor="99.000.000-0",
            mercado="ACN",
            tipo_sociedad="A",
        )
        db.add(inst)
        db.flush()

    evento = (
        db.query(EventoCapital)
        .filter(
            EventoCapital.instrumento_id == inst.id,
            EventoCapital.ejercicio_tributario == fecha_pago.year,
            EventoCapital.secuencia_evento == body.secuencia,
            EventoCapital.fecha_pago == fecha_pago,
        )
        .first()
    )
    if evento is None:
        evento = EventoCapital(
            instrumento_id=inst.id,
            ejercicio_tributario=fecha_pago.year,
            secuencia_evento=body.secuencia,
            numero_dividendo=1,
            fecha_pago=fecha_pago,
            descripcion_evento=body.descripcion.strip(),
            valor_historico=Decimal("0"),
        )
        db.add(evento)
        db.flush()

    existente = (
        db.query(CalificacionCabecera)
        .filter(
            CalificacionCabecera.corredora_id == ctx["corredora_id"],
            CalificacionCabecera.evento_id == evento.id,
            CalificacionCabecera.tipo_certificado == body.tipo_certificado,
        )
        .first()
    )
    if existente is not None:
        raise HTTPException(status_code=409, detail="ya existe una calificacion para ese evento y certificado")

    calif = CalificacionCabecera(
        corredora_id=ctx["corredora_id"],
        evento_id=evento.id,
        tipo_certificado=body.tipo_certificado,
        origen_datos=body.origen_datos,
        estado="ACTIVA",
        usuario_registro_id=ctx["usuario_id"],
    )
    db.add(calif)
    db.flush()

    valores_dec = {
        c: Decimal(str(body.factores.get(c, "0")).replace(",", "."))
        for c in CAMPOS_TODOS
    }
    fac = FactoresMensuales(calificacion_id=calif.id, **valores_dec)
    db.add(fac)
    db.flush()

    registrar_evento_auditoria(
        db,
        corredora_id=ctx["corredora_id"],
        usuario_id=ctx["usuario_id"],
        tabla_afectada="tributario.calificaciones_cabecera",
        registro_id=calif.id,
        operacion="INSERT",
        valor_nuevo={"instrumento": nemo, "secuencia": body.secuencia, "suma_base": str(suma)},
        direccion_ip=ctx["ip"],
        user_agent=ctx["user_agent"],
    )
    db.commit()
    db.refresh(calif)

    log.info("INGRESO_MANUAL_OK | id=%s instrumento=%s suma=%s", str(calif.id), nemo, str(suma))
    return _serializar_calificacion(calif, evento, inst, fac)


@router.put("/{id}")
def modificar_calificacion(
    id: UUID,
    body: CalificacionEditarBody,
    ctx: dict = Depends(requerir_roles("OPERADOR_CORREDORA", "ADMIN_SISTEMA")),
    db: Session = Depends(get_db),
):
    # paso 4: buscar calificacion y validar nuevos factores si vienen
    fila = (
        db.query(CalificacionCabecera, EventoCapital, Instrumento, FactoresMensuales)
        .join(EventoCapital, CalificacionCabecera.evento_id == EventoCapital.id)
        .join(Instrumento, EventoCapital.instrumento_id == Instrumento.id)
        .outerjoin(FactoresMensuales, FactoresMensuales.calificacion_id == CalificacionCabecera.id)
        .filter(CalificacionCabecera.id == id, CalificacionCabecera.corredora_id == ctx["corredora_id"])
        .first()
    )
    if fila is None:
        raise HTTPException(status_code=404, detail="calificacion no encontrada")

    calif, evento, inst, fac = fila
    anterior = {"descripcion": evento.descripcion_evento, "estado": calif.estado}

    if body.factores is not None:
        valido, suma, mensaje = validar_suma_factores(body.factores)
        if not valido:
            raise HTTPException(status_code=422, detail=mensaje)
        if fac is None:
            fac = FactoresMensuales(calificacion_id=calif.id)
            db.add(fac)
        for c in CAMPOS_TODOS:
            if c in body.factores:
                setattr(fac, c, Decimal(str(body.factores[c]).replace(",", ".")))

    if body.descripcion is not None:
        evento.descripcion_evento = body.descripcion.strip()
    if body.estado is not None:
        calif.estado = body.estado

    registrar_evento_auditoria(
        db,
        corredora_id=ctx["corredora_id"],
        usuario_id=ctx["usuario_id"],
        tabla_afectada="tributario.calificaciones_cabecera",
        registro_id=calif.id,
        operacion="UPDATE",
        valor_anterior=anterior,
        valor_nuevo={"descripcion": evento.descripcion_evento, "estado": calif.estado, "motivo": body.motivo},
        direccion_ip=ctx["ip"],
        user_agent=ctx["user_agent"],
    )
    db.commit()
    log.info("MODIFICAR_OK | id=%s motivo=%s", str(calif.id), body.motivo)
    return _serializar_calificacion(calif, evento, inst, fac)


@router.delete("/{id}")
def eliminar_calificacion(
    id: UUID,
    ctx: dict = Depends(requerir_roles("OPERADOR_CORREDORA", "ADMIN_SISTEMA")),
    db: Session = Depends(get_db),
):
    # paso 5: anular calificacion (borrado logico) y dejar trazabilidad
    calif = (
        db.query(CalificacionCabecera)
        .filter(CalificacionCabecera.id == id, CalificacionCabecera.corredora_id == ctx["corredora_id"])
        .first()
    )
    if calif is None:
        raise HTTPException(status_code=404, detail="calificacion no encontrada")

    estado_previo = calif.estado
    calif.estado = "ANULADA"
    registrar_evento_auditoria(
        db,
        corredora_id=ctx["corredora_id"],
        usuario_id=ctx["usuario_id"],
        tabla_afectada="tributario.calificaciones_cabecera",
        registro_id=calif.id,
        operacion="DELETE",
        valor_anterior={"estado": estado_previo},
        valor_nuevo={"estado": "ANULADA"},
        direccion_ip=ctx["ip"],
        user_agent=ctx["user_agent"],
    )
    db.commit()
    log.info("ELIMINAR_OK | id=%s", str(calif.id))
    return {"message": "calificacion anulada", "id": str(calif.id)}
