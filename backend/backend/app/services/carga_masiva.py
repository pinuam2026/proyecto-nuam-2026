# engelberth: servicio de carga masiva csv por factores o montos
# valida fila por fila antes de guardar en las tablas de victor y deja el detalle si algo falla para qa de matias

import csv
import hashlib
import io
from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from sqlalchemy.orm import Session

from app.core.logger import log
from app.models.auditoria import LoteCarga
from app.models.core import Instrumento
from app.models.tributario import CalificacionCabecera, EventoCapital, FactoresMensuales
from app.services.auditoria import registrar_evento_auditoria
from app.services.calculo_factores import (
    CAMPOS_TODOS,
    calcular_factores_desde_montos,
    validar_suma_factores,
)


def _parsear_fecha(texto: str) -> date:
    # paso 1: aceptar formato dd-mm-yyyy, yyyy-mm-dd o dd/mm/yyyy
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
    # paso 2: leer columnas f08..f37 o factor_08..factor_37 desde el csv
    valores: dict[str, Decimal] = {}
    for n in range(8, 38):
        clave_larga = f"factor_{n:02d}"
        clave_corta = f"f{n:02d}"
        clave_num = f"f{n}"
        bruto = (
            fila.get(clave_larga)
            or fila.get(clave_corta)
            or fila.get(clave_num)
            or "0"
        )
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
    # paso 3: calcular hash sha-256 del archivo para integridad forense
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

    # paso 4: normalizar nombres de columnas a minusculas sin espacios
    lector.fieldnames = [c.strip().lower() for c in lector.fieldnames]
    filas = list(lector)
    total_filas = len(filas)
    procesadas = 0
    actualizadas = 0
    erroneas = 0
    errores_detalle: list[dict] = []

    for idx, fila in enumerate(filas, start=2):
        try:
            nemo = (fila.get("instrumento") or fila.get("nemo") or "").strip().upper()
            if not nemo:
                raise ValueError("falta el codigo de instrumento")

            fecha_raw = fila.get("fecha_pago") or fila.get("fecha") or ""
            fecha_pago = _parsear_fecha(fecha_raw)
            secuencia = int((fila.get("secuencia") or fila.get("secuencia_evento") or "0").strip())
            if secuencia <= 0:
                raise ValueError("secuencia de evento debe ser mayor a 0")

            descripcion = (fila.get("descripcion") or f"DIVIDENDO {nemo}").strip()
            cert = (fila.get("tipo_certificado") or tipo_certificado).strip().upper()
            if cert not in {"CERT_70", "CERT_44"}:
                cert = tipo_certificado

            # paso 5: calcular o validar factores segun el modo de carga
            valores_crudos = _extraer_valores_fila(fila)
            if tipo_carga.upper() == "MONTOS":
                resultado = calcular_factores_desde_montos(valores_crudos)
                factores_finales = {k: Decimal(v) for k, v in resultado["factores"].items()}
            else:
                valido, suma, msg = validar_suma_factores(valores_crudos)
                if not valido:
                    raise ValueError(msg)
                factores_finales = valores_crudos

            # paso 6: buscar o crear instrumento y evento de capital
            instrumento = db.query(Instrumento).filter(Instrumento.nemo == nemo).first()
            if instrumento is None:
                instrumento = Instrumento(
                    nemo=nemo,
                    razon_social_emisor=f"{nemo} S.A.",
                    rut_emisor="99.000.000-0",
                    mercado="ACN",
                    tipo_sociedad="A",
                )
                db.add(instrumento)
                db.flush()

            evento = (
                db.query(EventoCapital)
                .filter(
                    EventoCapital.instrumento_id == instrumento.id,
                    EventoCapital.ejercicio_tributario == fecha_pago.year,
                    EventoCapital.secuencia_evento == secuencia,
                    EventoCapital.fecha_pago == fecha_pago,
                )
                .first()
            )
            if evento is None:
                evento = EventoCapital(
                    instrumento_id=instrumento.id,
                    ejercicio_tributario=fecha_pago.year,
                    secuencia_evento=secuencia,
                    numero_dividendo=1,
                    fecha_pago=fecha_pago,
                    descripcion_evento=descripcion,
                    valor_historico=Decimal("0"),
                )
                db.add(evento)
                db.flush()

            # paso 7: upsert de calificacion y factores en bd
            calif = (
                db.query(CalificacionCabecera)
                .filter(
                    CalificacionCabecera.corredora_id == corredora_id,
                    CalificacionCabecera.evento_id == evento.id,
                    CalificacionCabecera.tipo_certificado == cert,
                )
                .first()
            )
            if calif is None:
                calif = CalificacionCabecera(
                    corredora_id=corredora_id,
                    evento_id=evento.id,
                    tipo_certificado=cert,
                    origen_datos="CARGA_MASIVA_CSV",
                    estado="ACTIVA",
                    usuario_registro_id=usuario_id,
                )
                db.add(calif)
                db.flush()
                factores_obj = FactoresMensuales(calificacion_id=calif.id, **factores_finales)
                db.add(factores_obj)
                db.flush()
                registrar_evento_auditoria(
                    db,
                    corredora_id=corredora_id,
                    usuario_id=usuario_id,
                    tabla_afectada="tributario.calificaciones_cabecera",
                    registro_id=calif.id,
                    operacion="INSERT",
                    valor_nuevo={"instrumento": nemo, "secuencia": secuencia, "lote": nombre_archivo},
                    direccion_ip=ip,
                    user_agent=user_agent,
                )
                procesadas += 1
            else:
                factores_obj = (
                    db.query(FactoresMensuales)
                    .filter(FactoresMensuales.calificacion_id == calif.id)
                    .first()
                )
                if factores_obj is None:
                    factores_obj = FactoresMensuales(calificacion_id=calif.id, **factores_finales)
                    db.add(factores_obj)
                else:
                    for campo in CAMPOS_TODOS:
                        setattr(factores_obj, campo, factores_finales[campo])
                calif.origen_datos = "CARGA_MASIVA_CSV"
                calif.estado = "ACTIVA"
                db.flush()
                registrar_evento_auditoria(
                    db,
                    corredora_id=corredora_id,
                    usuario_id=usuario_id,
                    tabla_afectada="tributario.calificaciones_cabecera",
                    registro_id=calif.id,
                    operacion="UPDATE",
                    valor_nuevo={"instrumento": nemo, "secuencia": secuencia, "lote": nombre_archivo},
                    direccion_ip=ip,
                    user_agent=user_agent,
                )
                actualizadas += 1
        except Exception as exc:
            erroneas += 1
            errores_detalle.append({"fila": idx, "error": str(exc)})
            log.warning("CARGA_MASIVA_ERROR_FILA | archivo=%s fila=%d error=%s", nombre_archivo, idx, str(exc))

    # paso 8: guardar resumen del lote en auditoria.lotes_carga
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
        errores_detalle=errores_detalle,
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
