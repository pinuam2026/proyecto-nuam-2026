# genera una captura png estilo consola cmd con el log real con fecha y hora
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

LOG_FILE = Path(__file__).resolve().parents[1] / "logs" / "nuam_sistema.log"
OUT_IMG = Path(__file__).resolve().parent / "05_log_en_vivo.png"


def main():
    lineas = LOG_FILE.read_text(encoding="utf-8", errors="ignore").splitlines()[-28:]
    if not lineas:
        lineas = ["(sin eventos todavia)"]

    ancho, alto = 1280, 680
    img = Image.new("RGB", (ancho, alto), (12, 14, 18))
    draw = ImageDraw.Draw(img)

    # barra superior estilo ventana cmd
    draw.rectangle([0, 0, ancho, 36], fill=(28, 32, 40))
    draw.text((16, 10), "CMD - NUAM MONITOR DE LOG EN VIVO (logs/nuam_sistema.log)", fill=(230, 235, 240))

    y = 48
    for linea in lineas:
        color = (110, 231, 183)
        if "| WARNING" in linea:
            color = (252, 211, 77)
        elif "| CRITICAL" in linea:
            color = (248, 113, 113)
        draw.text((16, y), linea[:155], fill=color)
        y += 22

    img.save(OUT_IMG)
    print("CAPTURA_LOG_OK:", OUT_IMG)


if __name__ == "__main__":
    main()
