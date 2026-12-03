# conexion a postgresql y sesiones de sqlalchemy

from collections.abc import Generator
from functools import lru_cache

from fastapi import HTTPException, status
from sqlalchemy import Engine, create_engine
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings


def _normalizar_url_postgresql(database_url: str) -> str:
    # cambia postgresql:// a postgresql+psycopg:// para usar psycopg3
    if database_url.startswith("postgresql://"):
        return database_url.replace("postgresql://", "postgresql+psycopg://", 1)
    if database_url.startswith("postgres://"):
        return database_url.replace("postgres://", "postgresql+psycopg://", 1)
    if database_url.startswith("postgresql+psycopg://"):
        return database_url
    raise RuntimeError(
        "DATABASE_URL debe utilizar PostgreSQL. Se admite postgresql:// o "
        "postgresql+psycopg:// con el controlador psycopg 3."
    )


@lru_cache(maxsize=1)
def get_engine() -> Engine:
    # crea el motor de bd la primera vez que se usa
    database_url = get_settings().database_url
    if not database_url:
        raise RuntimeError("La variable de entorno DATABASE_URL no está configurada.")

    return create_engine(
        _normalizar_url_postgresql(database_url),
        echo=get_settings().database_echo,
        pool_pre_ping=True,
        pool_recycle=1800,
    )


@lru_cache(maxsize=1)
def get_session_factory() -> sessionmaker[Session]:
    # devuelve la fabrica de sesiones
    return sessionmaker(
        bind=get_engine(),
        class_=Session,
        autoflush=False,
        expire_on_commit=False,
    )


def get_db() -> Generator[Session, None, None]:
    # abre una sesion por peticion y la cierra al terminar
    try:
        session = get_session_factory()()
    except (RuntimeError, SQLAlchemyError) as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="No fue posible inicializar la conexión con la base de datos.",
        ) from exc

    try:
        yield session
    finally:
        session.close()


def cerrar_conexiones() -> None:
    # cierra todas las conexiones abiertas del pool
    if get_engine.cache_info().currsize:
        get_engine().dispose()
    get_session_factory.cache_clear()
    get_engine.cache_clear()
