# servicio para convertir archivos pdf, txt o csv desordenados al formato csv limpio de nuam
# el usuario sube el archivo y descarga el csv listo para la carga masiva

import csv
import io
import re

from pypdf import PdfReader

from app.core.logger import log

COLUMNAS_NUAM = [
    "instrumento",
    "fecha_pago",
    "descripcion",
    "secuencia",
    "tipo_certificado",
] + [f"f{n:02d}" for n in range(8, 38)]


def _limpiar_lineas_texto(texto: str) -> list[list[str]]:
    # paso 1: separar lineas y detectar columnas separadas por ; , tab | o multiples espacios
    filas_limpias: list[list[str]] = []
    for linea in texto.splitlines():
        linea = linea.strip()
        if not linea:
            continue
        # ignorar encabezados obvios
        if "instrumento" in linea.lower() and ("fecha" in linea.lower() or "f08" in linea.lower()):
            continue

        if ";" in linea:
            partes = [p.strip() for p in linea.split(";")]
        elif "\t" in linea:
            partes = [p.strip() for p in linea.split("\t")]
        elif "|" in linea:
            partes = [p.strip() for p in linea.split("|")]
        elif "," in linea and not re.search(r"\d,\d{4,8}", linea):
            partes = [p.strip() for p in linea.split(",")]
        else:
            partes = [p.strip() for p in re.split(r"\s{2,}|\s+", linea)]

        # verificar si la primera columna parece un nemotecnico bursatil (ej: COPEC, ACME)
        if len(partes) >= 4 and re.match(r"^[A-Za-z0-9\-]{2,15}$", partes[0]):
            filas_limpias.append(partes)
    return filas_limpias


def convertir_archivo_a_csv_nuam(contenido_bytes: bytes, nombre_archivo: str) -> bytes:
    # paso 2: extraer texto segun extension del archivo recibido
    nombre_lower = nombre_archivo.lower()
    texto_extraido = ""

    if nombre_lower.endswith(".pdf"):
        lector_pdf = PdfReader(io.BytesIO(contenido_bytes))
        paginas = [pag.extract_text() or "" for pag in lector_pdf.pages]
        texto_extraido = "\n".join(paginas)
    else:
        try:
            texto_extraido = contenido_bytes.decode("utf-8-sig")
        except UnicodeDecodeError:
            texto_extraido = contenido_bytes.decode("latin-1")

    filas = _limpiar_lineas_texto(texto_extraido)
    log.info("CONVERSOR_CSV | archivo=%s filas_detectadas=%d", nombre_archivo, len(filas))

    # paso 3: armar csv limpio con separador punto y coma y las 35 columnas oficiales
    salida = io.StringIO()
    escritor = csv.writer(salida, delimiter=";", lineterminator="\n")
    escritor.writerow(COLUMNAS_NUAM)

    for partes in filas:
        instrumento = partes[0].upper() if len(partes) > 0 else ""
        fecha_pago = partes[1] if len(partes) > 1 else "2025-04-01"
        descripcion = partes[2] if len(partes) > 2 else f"DIVIDENDO {instrumento}"
        secuencia = re.sub(r"\D", "", partes[3]) if len(partes) > 3 else "100001"
        if not secuencia:
            secuencia = "100001"
        cert = partes[4].upper() if len(partes) > 4 and partes[4].upper() in {"CERT_70", "CERT_44"} else "CERT_70"

        # completar los 30 factores (f08 a f37) con 0.00000000 si faltan columnas
        factores = []
        inicio_factores = 5 if len(partes) > 5 and partes[4].upper() in {"CERT_70", "CERT_44"} else 4
        datos_factores = partes[inicio_factores:]
        for i in range(30):
            if i < len(datos_factores):
                val = datos_factores[i].replace(",", ".").strip()
                factores.append(val if re.match(r"^\d+(\.\d+)?$", val) else "0.00000000")
            else:
                factores.append("0.00000000")

        escritor.writerow([instrumento, fecha_pago, descripcion, secuencia, cert] + factores)

    return salida.getvalue().encode("utf-8-sig")
