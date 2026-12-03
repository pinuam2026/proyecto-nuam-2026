# modulo de logs del sistema nuam
# guarda todo en consola y en un archivo de texto para poder verlo en cmd

import logging
from pathlib import Path

# paso 1: definir carpeta de logs en la raiz del proyecto nuam-app
LOG_DIR = Path(__file__).resolve().parents[4] / "logs"
LOG_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = LOG_DIR / "nuam_sistema.log"


def configurar_logger(nombre: str = "nuam") -> logging.Logger:
    # paso 2: crear logger si no tiene handlers todavia
    logger = logging.getLogger(nombre)
    if logger.handlers:
        return logger

    logger.setLevel(logging.INFO)
    formato = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )

    # paso 3: handler para mostrar en consola / cmd en vivo
    consola = logging.StreamHandler()
    consola.setFormatter(formato)
    logger.addHandler(consola)

    # paso 4: handler para guardar el historial en archivo
    archivo = logging.FileHandler(LOG_FILE, encoding="utf-8")
    archivo.setFormatter(formato)
    logger.addHandler(archivo)

    return logger


log = configurar_logger("nuam.api")
