# script de demo 06: convierte un archivo desordenado (txt o pdf) a csv limpio de nuam
# guarda el archivo resultante en demo_scripts/datos/nuam_limpio_generado.csv

from pathlib import Path
import httpx

API = "http://localhost:4000/api/v1"
ENTRADA = Path(__file__).parent / "datos" / "desordenado_ejemplo.txt"
SALIDA = Path(__file__).parent / "datos" / "nuam_limpio_generado.csv"


def main():
    print("=== PRUEBA 06: CONVERSOR DE ARCHIVO A CSV LIMPIO ===")
    with open(ENTRADA, "rb") as f:
        res = httpx.post(
            f"{API}/cargas-masivas/convertir-csv",
            files={"archivo": (ENTRADA.name, f, "text/plain")},
            timeout=15.0,
        )
    print("status http:", res.status_code)
    SALIDA.write_bytes(res.content)
    print("csv limpio guardado en:", SALIDA)
    print("primeras lineas:")
    for linea in SALIDA.read_text(encoding="utf-8-sig").splitlines():
        print(" ", linea[:110])


if __name__ == "__main__":
    main()
