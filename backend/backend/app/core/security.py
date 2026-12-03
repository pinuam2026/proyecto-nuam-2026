# modulo de seguridad, hashes, jwt y control de roles (rbac)
# implementado paso a paso usando librerias estandar de python

import base64
import hashlib
import hmac
import json
import os
import time
from typing import Callable
from uuid import UUID

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.logger import log
from app.models.core import Rol, Usuario

# paso 1: clave secreta para firmar tokens (en produccion va en variable de entorno)
JWT_SECRET = os.getenv("JWT_SECRET", "nuam_clave_secreta_desarrollo_2025")
JWT_EXPIRE_SECONDS = 3600 * 8

# paso 2: control de intentos fallidos en memoria (bloqueo tras 5 intentos)
MAX_INTENTOS_FALLIDOS = 5
TIEMPO_BLOQUEO_SEG = 300
_intentos_fallidos: dict[str, list[float]] = {}

esquema_bearer = HTTPBearer(auto_error=False)


def hash_password(password: str, salt: str | None = None) -> str:
    # paso 3: generar hash pbkdf2 con sha256 y 100 mil iteraciones
    if salt is None:
        salt = base64.b64encode(os.urandom(12)).decode("ascii")
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), 100000)
    digest = base64.b64encode(dk).decode("ascii")
    return f"pbkdf2_sha256:100000:{salt}:{digest}"


def verificar_password(password: str, hash_guardado: str) -> bool:
    # paso 4: comparar clave ingresada contra el hash guardado en bd
    try:
        partes = hash_guardado.split(":")
        if len(partes) != 4 or partes[0] != "pbkdf2_sha256":
            return False
        iteraciones = int(partes[1])
        salt = partes[2]
        digest_esperado = partes[3]
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), iteraciones)
        digest_actual = base64.b64encode(dk).decode("ascii")
        return hmac.compare_digest(digest_actual, digest_esperado)
    except Exception:
        return False


def esta_bloqueado(correo: str) -> bool:
    # paso 5: revisar si el usuario supero los 5 intentos fallidos recientes
    ahora = time.time()
    lista = [t for t in _intentos_fallidos.get(correo, []) if ahora - t < TIEMPO_BLOQUEO_SEG]
    _intentos_fallidos[correo] = lista
    return len(lista) >= MAX_INTENTOS_FALLIDOS


def registrar_intento_fallido(correo: str) -> int:
    # paso 6: guardar marca de tiempo del intento fallido
    ahora = time.time()
    lista = [t for t in _intentos_fallidos.get(correo, []) if ahora - t < TIEMPO_BLOQUEO_SEG]
    lista.append(ahora)
    _intentos_fallidos[correo] = lista
    return len(lista)


def limpiar_intentos(correo: str) -> None:
    _intentos_fallidos.pop(correo, None)


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def crear_token(payload: dict, expiracion_seg: int = JWT_EXPIRE_SECONDS) -> str:
    # paso 7: armar jwt hs256 manualmente (header + payload + firma)
    header = {"alg": "HS256", "typ": "JWT"}
    datos = dict(payload)
    datos["exp"] = int(time.time()) + expiracion_seg
    parte_h = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    parte_p = _b64url_encode(json.dumps(datos, separators=(",", ":")).encode("utf-8"))
    mensaje = f"{parte_h}.{parte_p}".encode("ascii")
    firma = hmac.new(JWT_SECRET.encode("utf-8"), mensaje, hashlib.sha256).digest()
    return f"{parte_h}.{parte_p}.{_b64url_encode(firma)}"


def decodificar_token(token: str) -> dict:
    # paso 8: validar firma y expiracion del token jwt
    try:
        partes = token.split(".")
        if len(partes) != 3:
            raise ValueError("formato invalido")
        mensaje = f"{partes[0]}.{partes[1]}".encode("ascii")
        firma_esperada = hmac.new(JWT_SECRET.encode("utf-8"), mensaje, hashlib.sha256).digest()
        firma_actual = _b64url_decode(partes[2])
        if not hmac.compare_digest(firma_actual, firma_esperada):
            raise ValueError("firma invalida")
        datos = json.loads(_b64url_decode(partes[1]).decode("utf-8"))
        if datos.get("exp", 0) < int(time.time()):
            raise ValueError("token expirado")
        return datos
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="token invalido o expirado",
        ) from exc


def verificar_codigo_mfa(codigo: str) -> bool:
    # paso 9: aceptar codigo demo 123456 para pruebas de presentacion
    return codigo.strip() == "123456"


def obtener_contexto_usuario(
    request: Request,
    credenciales: HTTPAuthorizationCredentials | None = Depends(esquema_bearer),
    db: Session = Depends(get_db),
) -> dict:
    # paso 10: obtener usuario desde token bearer o desde usuario demo si no hay token
    if credenciales is not None:
        datos = decodificar_token(credenciales.credentials)
        if datos.get("tipo") == "mfa_pendiente":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="debe completar la verificacion mfa primero",
            )
        return {
            "usuario_id": UUID(datos["sub"]),
            "corredora_id": UUID(datos["corredora_id"]),
            "rol": datos["rol"],
            "correo": datos["correo"],
            "ip": request.client.host if request.client else "127.0.0.1",
            "user_agent": request.headers.get("user-agent", "desconocido"),
        }

    # si la peticion no trae token, usamos el operador demo para no bloquear pruebas locales
    usuario_demo = db.query(Usuario).filter(Usuario.correo == "operador@demo.test").first()
    if usuario_demo is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="autenticacion requerida",
        )
    rol_obj = db.query(Rol).filter(Rol.id == usuario_demo.rol_id).first()
    return {
        "usuario_id": usuario_demo.id,
        "corredora_id": usuario_demo.corredora_id,
        "rol": rol_obj.nombre if rol_obj else "OPERADOR_CORREDORA",
        "correo": usuario_demo.correo,
        "ip": request.client.host if request.client else "127.0.0.1",
        "user_agent": request.headers.get("user-agent", "desconocido"),
    }


def requerir_roles(*roles_permitidos: str) -> Callable:
    # paso 11: verificar que el rol del usuario tenga permiso para la accion
    def _validador(ctx: dict = Depends(obtener_contexto_usuario)) -> dict:
        if ctx["rol"] not in roles_permitidos:
            log.warning(
                "acceso denegado rbac | usuario=%s rol=%s requeridos=%s",
                ctx["correo"],
                ctx["rol"],
                roles_permitidos,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"rol {ctx['rol']} no tiene permiso para esta operacion",
            )
        return ctx

    return _validador
