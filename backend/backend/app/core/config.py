# configuracion de variables de entorno del backend

import os
from dataclasses import dataclass


@dataclass(frozen=True, slots=True)
class Settings:
    # clase para guardar configuracion de la bd

    database_url: str | None
    database_echo: bool


def get_settings() -> Settings:
    # lee la url de la bd desde el .env sin conectarse todavia
    return Settings(
        database_url=os.getenv("DATABASE_URL"),
        database_echo=os.getenv("DATABASE_ECHO", "false").strip().lower() in {"1", "true", "yes"},
    )
