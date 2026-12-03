# engelberth: servicio de carga masiva csv optimizado en lote para cumplir < 5s en 5000 filas (rnf-04)
# valida fila por fila antes de guardar en las tablas de victor y deja el detalle si algo falla para qa de matias

import csv
import hashlib
import io
import uuid
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy import insert
from sqlalchemy.orm import Session

from app.core.logger import log
from app.models.auditoria import LoteCarga, Trazabilidad
from app.models.core import Instrumento
from app.models.tributario import CalificacionCabecera, EventoCapital, FactoresMensuales
from app.services.calculo_factores import (
    CAMPOS_TODOS,
    calcular_factores_desde_montos,
    validar_suma_factores,
)


def _parsear_fecha(texto: str) -> date:
    limpio = texto.strip()
    for fmt in ("%Y-%m-%d", "%d-%m-%Y", "%d/%m/%Y"):
        try:
            return datetime.strptime(limpio, fmt).date()
        except ValueError:
            continue
    raise ValueError(f"fecha invalida '{texto}', use YYYY-MM-DD o DD-MM-YYYY")


def _detectar_delimitador(contenido: str) -> str:
    primera_linea = contenido.splitlines()[0] if contenido.splitlines() else ""
    if primera_linea.count(";") >= primera_linea.count(","):
        return ";"
    return ","


def _extraer_valores_fila(fila: dict[str, str]) -> dict[str, Decimal]:
    valores: dict[str, Decimal] = {}
    for n in range(8, 38):
        clave_larga = f"factor_{n:02d}"
        clave_corta = f"f{n:02d}"
        clave_num = f"f{n}"
        bruto = fila.get(clave_larga) or fila.get(clave_corta) or fila.get(clave_num) or "0"
        texto = str(bruto).strip().replace(",", ".")
        valores[clave_larga] = Decimal(texto) if texto else Decimal("0")
    return valores


def procesar_carga_csv(
    db: Session,
    *,
    contenido_bytes: bytes,
    nombre_archivo: str,
    tipo_carga: str,
    tipo_certificado: str,
    corredora_id: UUID,
    usuario_id: UUID,
    ip: str = "127.0.0.1",
    user_agent: str = "nuam-api",
) -> dict:
    # paso 1: calcular sha-256 del archivo
    sha256 = hashlib.sha256(contenido_bytes).hexdigest()
    log.info(
        "CARGA_MASIVA_INICIO | archivo=%s tipo=%s cert=%s sha256=%s",
        nombre_archivo,
        tipo_carga,
        tipo_certificado,
        sha256[:12],
    )

    try:
        texto = contenido_bytes.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = contenido_bytes.decode("latin-1")

    delimitador = _detectar_delimitador(texto)
    lector = csv.DictReader(io.StringIO(texto), delimiter=delimitador)
    if not lector.fieldnames:
        raise ValueError("el archivo csv esta vacio o no tiene encabezados")

    lector.fieldnames = [c.strip().lower() for c in lector.fieldnames]
    filas = list(lector)
    total_filas = len(filas)
    procesadas = 0
    actualizadas = 0
    erroneas = 0
    errores_detalle: list[dict] = []

    # paso 2: precargar catalogos en memoria para evitar miles de consultas sql individuales
    cache_inst = {i.nemo: i for i in db.query(Instrumento).all()}
    cache_eventos = {
        (e.instrumento_id, e.ejercicio_tributario, e.secuencia_evento, e.fecha_pago): e
        for e in db.query(EventoCapital).all()
    }
    cache_calif = {
        (c.evento_id, c.tipo_certificado): c
        for c in db.query(CalificacionCabecera)
        .filter(CalificacionCabecera.corredora_id == corredora_id)
        .all()
    }
    cache_factores = {
        f.calificacion_id: f
        for f in db.query(FactoresMensuales)
        .join(CalificacionCabecera, FactoresMensuales.calificacion_id == CalificacionCabecera.id)
        .filter(CalificacionCabecera.corredora_id == corredora_id)
        .all()
    }

    nuevos_eventos: list[EventoCapital] = []
    nuevas_califs: list[CalificacionCabecera] = []
    nuevos_factores: list[FactoresMensuales] = []
    nuevas_auditorias: list[Trazabilidad] = []

    for idx, fila in enumerate(filas, start=2):
        try:
            nemo = (fila.get("instrumento") or fila.get("nemo") or "").strip().upper()
            if not nemo:
                raise ValueError("falta el codigo de instrumento")

            fecha_pago = _parsear_fecha(fila.get("fecha_pago") or fila.get("fecha") or "")
            secuencia = int((fila.get("secuencia") or fila.get("secuencia_evento") or "0").strip())
            if secuencia <= 0:
                raise ValueError("secuencia de evento debe ser mayor a 0")

            descripcion = (fila.get("descripcion") or f"DIVIDENDO {nemo}").strip()
            cert = (fila.get("tipo_certificado") or tipo_certificado).strip().upper()
            if cert not in {"CERT_70", "CERT_44"}:
                cert = tipo_certificado

            valores_crudos = _extraer_valores_fila(fila)
            if tipo_carga.upper() == "MONTOS":
                resultado = calcular_factores_desde_montos(valores_crudos)
                factores_finales = {k: Decimal(v) for k, v in resultado["factores"].items()}
            else:
                valido, _, msg = validar_suma_factores(valores_crudos)
                if not valido:
                    raise ValueError(msg)
                factores_finales = valores_crudos

            inst = cache_inst.get(nemo)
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
                cache_inst[nemo] = inst

            clave_ev = (inst.id, fecha_pago.year, secuencia, fecha_pago)
            evento = cache_eventos.get(clave_ev)
            if evento is None:
                evento = EventoCapital(
                    id=uuid.uuid4(),
                    instrumento_id=inst.id,
                    ejercicio_tributario=fecha_pago.year,
                    secuencia_evento=secuencia,
                    numero_dividendo=1,
                    fecha_pago=fecha_pago,
                    descripcion_evento=descripcion,
                    valor_historico=Decimal("0"),
                )
                nuevos_eventos.append(evento)
                cache_eventos[clave_ev] = evento

            clave_cal = (evento.id, cert)
            calif = cache_calif.get(clave_cal)
            if calif is None:
                calif_id = uuid.uuid4()
                calif = CalificacionCabecera(
                    id=calif_id,
                    corredora_id=corredora_id,
                    evento_id=evento.id,
                    tipo_certificado=cert,
                    origen_datos="CARGA_MASIVA_CSV",
                    estado="ACTIVA",
                    usuario_registro_id=usuario_id,
                )
                nuevas_califs.append(calif)
                cache_calif[clave_cal] = calif

                fac = FactoresMensuales(id=uuid.uuid4(), calificacion_id=calif_id, **factores_finales)
                nuevos_factores.append(fac)
                cache_factores[calif_id] = fac

                nuevas_auditorias.append(
                    Trazabilidad(
                        corredora_id=corredora_id,
                        usuario_id=usuario_id,
                        tabla_afectada="tributario.calificaciones_cabecera",
                        registro_id=calif_id,
                        operacion="INSERT",
                        valor_nuevo={"instrumento": nemo, "secuencia": secuencia, "lote": nombre_archivo},
                        direccion_ip=ip,
                        user_agent=user_agent,
                    )
                )
                procesadas += 1
            else:
                fac = cache_factores.get(calif.id)
                if fac is None:
                    fac = FactoresMensuales(id=uuid.uuid4(), calificacion_id=calif.id, **factores_finales)
                    nuevos_factores.append(fac)
                    cache_factores[calif.id] = fac
                else:
                    for campo in CAMPOS_TODOS:
                        setattr(fac, campo, factores_finales[campo])
                calif.origen_datos = "CARGA_MASIVA_CSV"
                calif.estado = "ACTIVA"
                nuevas_auditorias.append(
                    Trazabilidad(
                        corredora_id=corredora_id,
                        usuario_id=usuario_id,
                        tabla_afectada="tributario.calificaciones_cabecera",
                        registro_id=calif.id,
                        operacion="UPDATE",
                        valor_nuevo={"instrumento": nemo, "secuencia": secuencia, "lote": nombre_archivo},
                        direccion_ip=ip,
                        user_agent=user_agent,
                    )
                )
                actualizadas += 1
        except Exception as exc:
            erroneas += 1
            errores_detalle.append({"fila": idx, "error": str(exc)})
            if erroneas <= 20:
                log.warning("CARGA_MASIVA_ERROR_FILA | archivo=%s fila=%d error=%s", nombre_archivo, idx, str(exc))

    # paso 3: insertar en bloques de 500 filas con multi-value insert (cumple 100k < 1 min)
    def _insertar_lotes(modelo, filas_dict: list[dict], tam: int = 500):
        for i in range(0, len(filas_dict), tam):
            db.execute(insert(modelo).values(filas_dict[i : i + tam]))

    if nuevos_eventos:
        _insertar_lotes(
            EventoCapital,
            [
                {
                    "id": e.id,
                    "instrumento_id": e.instrumento_id,
                    "ejercicio_tributario": e.ejercicio_tributario,
                    "secuencia_evento": e.secuencia_evento,
                    "numero_dividendo": e.numero_dividendo,
                    "fecha_pago": e.fecha_pago,
                    "descripcion_evento": e.descripcion_evento,
                    "valor_historico": e.valor_historico,
                }
                for e in nuevos_eventos
            ],
        )
    if nuevas_califs:
        _insertar_lotes(
            CalificacionCabecera,
            [
                {
                    "id": c.id,
                    "corredora_id": c.corredora_id,
                    "evento_id": c.evento_id,
                    "tipo_certificado": c.tipo_certificado,
                    "origen_datos": c.origen_datos,
                    "estado": c.estado,
                    "usuario_registro_id": c.usuario_registro_id,
                }
                for c in nuevas_califs
            ],
        )
    if nuevos_factores:
        _insertar_lotes(
            FactoresMensuales,
            [
                {
                    "id": f.id,
                    "calificacion_id": f.calificacion_id,
                    **{c: getattr(f, c) for c in CAMPOS_TODOS},
                }
                for f in nuevos_factores
            ],
        )
    if nuevas_auditorias:
        _insertar_lotes(
            Trazabilidad,
            [
                {
                    "corredora_id": a.corredora_id,
                    "usuario_id": a.usuario_id,
                    "tabla_afectada": a.tabla_afectada,
                    "registro_id": a.registro_id,
                    "operacion": a.operacion,
                    "valor_anterior": a.valor_anterior,
                    "valor_nuevo": a.valor_nuevo,
                    "direccion_ip": a.direccion_ip,
                    "user_agent": a.user_agent,
                }
                for a in nuevas_auditorias
            ],
        )

    if erroneas == 0 and (procesadas + actualizadas) > 0:
        estado_lote = "EXITOSA"
    elif (procesadas + actualizadas) > 0:
        estado_lote = "CON_ERRORES"
    else:
        estado_lote = "FALLIDA"

    lote = LoteCarga(
        corredora_id=corredora_id,
        usuario_id=usuario_id,
        nombre_archivo=nombre_archivo[:150],
        hash_sha256=sha256,
        total_filas=total_filas,
        filas_procesadas=procesadas,
        filas_actualizadas=actualizadas,
        filas_erroneas=erroneas,
        estado=estado_lote,
        errores_detalle=errores_detalle[:100],
        finalizado_el=datetime.utcnow(),
    )
    db.add(lote)
    db.commit()
    db.refresh(lote)

    log.info(
        "CARGA_MASIVA_FIN | lote=%s estado=%s total=%d ok=%d act=%d err=%d",
        str(lote.id),
        estado_lote,
        total_filas,
        procesadas,
        actualizadas,
        erroneas,
    )

    return {
        "lote_id": str(lote.id),
        "nombre_archivo": lote.nombre_archivo,
        "hash_sha256": lote.hash_sha256,
        "estado": lote.estado,
        "total_filas": lote.total_filas,
        "filas_procesadas": lote.filas_procesadas,
        "filas_actualizadas": lote.filas_actualizadas,
        "filas_erroneas": lote.filas_erroneas,
        "errores_detalle": lote.errores_detalle,
    }
