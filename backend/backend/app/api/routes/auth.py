# rutas de autenticacion, bloqueo tras 5 intentos fallidos y mfa

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from pydantic import BaseModel
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.logger import log
from app.core.security import (
    crear_token,
    decodificar_token,
    esta_bloqueado,
    limpiar_intentos,
    obtener_contexto_usuario,
    registrar_intento_fallido,
    verificar_codigo_mfa,
    verificar_password,
)
from app.models.core import Rol, Usuario
from app.services.auditoria import registrar_evento_auditoria

router = APIRouter(prefix="/auth", tags=["Autenticacion"])


class LoginBody(BaseModel):
    correo: str
    password: str


class MfaBody(BaseModel):
    mfa_token: str
    codigo_mfa: str


@router.post("/login")
def iniciar_sesion(body: LoginBody, request: Request, db: Session = Depends(get_db)):
    correo = body.correo.strip().lower()
    ip = request.client.host if request.client else "127.0.0.1"

    # paso 1: revisar si la cuenta esta bloqueada por 5 intentos fallidos
    if esta_bloqueado(correo):
        log.warning("LOGIN_BLOQUEADO | correo=%s ip=%s", correo, ip)
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="cuenta bloqueada temporalmente por 5 intentos fallidos",
        )

    # paso 2: buscar usuario y validar clave
    usuario = db.query(Usuario).filter(Usuario.correo == correo, Usuario.activo.is_(True)).first()
    if usuario is None or not verificar_password(body.password, usuario.hash_password):
        intentos = registrar_intento_fallido(correo)
        log.warning("LOGIN_FALLIDO | correo=%s intentos=%d ip=%s", correo, intentos, ip)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail=f"credenciales invalidas (intento {intentos} de 5)",
        )

    limpiar_intentos(correo)
    rol_obj = db.query(Rol).filter(Rol.id == usuario.rol_id).first()
    rol_nombre = rol_obj.nombre if rol_obj else "OPERADOR_CORREDORA"

    # paso 3: si tiene mfa habilitado, entregar token temporal
    if usuario.mfa_habilitado:
        mfa_token = crear_token(
            {
                "sub": str(usuario.id),
                "corredora_id": str(usuario.corredora_id),
                "rol": rol_nombre,
                "correo": usuario.correo,
                "tipo": "mfa_pendiente",
            },
            expiracion_seg=300,
        )
        log.info("LOGIN_MFA_PENDIENTE | correo=%s rol=%s", correo, rol_nombre)
        return {"mfa_requerido": True, "mfa_token": mfa_token, "token_type": "bearer"}

    # paso 4: si no tiene mfa, entregar token de acceso directo
    usuario.ultimo_acceso = datetime.now(timezone.utc)
    registrar_evento_auditoria(
        db,
        corredora_id=usuario.corredora_id,
        usuario_id=usuario.id,
        tabla_afectada="core.usuarios",
        registro_id=usuario.id,
        operacion="UPDATE",
        valor_nuevo={"evento": "LOGIN_OK"},
        direccion_ip=ip,
        user_agent=request.headers.get("user-agent", "nuam-web"),
    )
    db.commit()
    token = crear_token(
        {
            "sub": str(usuario.id),
            "corredora_id": str(usuario.corredora_id),
            "rol": rol_nombre,
            "correo": usuario.correo,
            "tipo": "access",
        }
    )
    return {"mfa_requerido": False, "access_token": token, "token_type": "bearer"}


@router.post("/mfa/verify")
def verificar_mfa(body: MfaBody, request: Request, db: Session = Depends(get_db)):
    # paso 5: validar token temporal y codigo mfa de 6 digitos
    datos = decodificar_token(body.mfa_token)
    if datos.get("tipo") != "mfa_pendiente":
        raise HTTPException(status_code=400, detail="token mfa invalido")
    if not verificar_codigo_mfa(body.codigo_mfa):
        log.warning("MFA_FALLIDO | correo=%s", datos.get("correo"))
        raise HTTPException(status_code=401, detail="codigo mfa incorrecto (use 123456 en demo)")

    token_final = crear_token(
        {
            "sub": datos["sub"],
            "corredora_id": datos["corredora_id"],
            "rol": datos["rol"],
            "correo": datos["correo"],
            "tipo": "access",
        }
    )
    ip = request.client.host if request.client else "127.0.0.1"
    log.info("MFA_OK | correo=%s rol=%s ip=%s", datos["correo"], datos["rol"], ip)
    return {"access_token": token_final, "token_type": "bearer", "rol": datos["rol"]}


@router.get("/me")
def usuario_actual(ctx: dict = Depends(obtener_contexto_usuario)):
    return {
        "usuario_id": str(ctx["usuario_id"]),
        "corredora_id": str(ctx["corredora_id"]),
        "correo": ctx["correo"],
        "rol": ctx["rol"],
    }
