# servicio de auditoria inmutable
# registra cada operacion en la tabla auditoria.trazabilidad y en el log de texto

from uuid import UUID

from sqlalchemy.orm import Session

from app.core.logger import log
from app.models.auditoria import Trazabilidad


def registrar_evento_auditoria(
    db: Session,
    *,
    corredora_id: UUID,
    usuario_id: UUID | None,
    tabla_afectada: str,
    registro_id: UUID,
    operacion: str,
    valor_anterior: dict | None = None,
    valor_nuevo: dict | None = None,
    direccion_ip: str = "127.0.0.1",
    user_agent: str = "nuam-api",
) -> Trazabilidad:
    # paso 1: crear registro append-only en auditoria.trazabilidad
    evento = Trazabilidad(
        corredora_id=corredora_id,
        usuario_id=usuario_id,
        tabla_afectada=tabla_afectada,
        registro_id=registro_id,
        operacion=operacion.upper(),
        valor_anterior=valor_anterior,
        valor_nuevo=valor_nuevo,
        direccion_ip=direccion_ip,
        user_agent=user_agent,
    )
    db.add(evento)
    db.flush()

    # paso 2: escribir tambien en el log del sistema para verlo en vivo en cmd
    log.info(
        "AUDITORIA | op=%s tabla=%s reg=%s usuario=%s ip=%s",
        operacion.upper(),
        tabla_afectada,
        str(registro_id),
        str(usuario_id) if usuario_id else "sistema",
        direccion_ip,
    )
    return evento
