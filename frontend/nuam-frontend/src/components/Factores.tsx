"use client";
import { crearCalificacionManual } from "@/lib/api";
import { BASE_COUNT, FACTORES, fmt8, toNum } from "@/lib/data";
import FactorGrid from "./FactorGrid";
import type { CabeceraIngreso } from "./Ingreso";
import Win, { CalifHead } from "./Win";

type Props = {
  factores: string[];
  setFactores: (f: string[]) => void;
  cabecera: CabeceraIngreso;
  go: (s: string) => void;
  toast: (m: string) => void;
};

// pantalla de validacion y guardado final de factores en postgresql
export default function Factores({ factores, setFactores, cabecera, go, toast }: Props) {
  const suma = factores.slice(0, BASE_COUNT).reduce((a, v) => a + toNum(v), 0);
  const ok = suma <= 1.00000001;

  const grabar = async () => {
    // paso 1: enviar cabecera y los 30 factores al endpoint post /calificaciones/
    const mapa: Record<string, string> = {};
    FACTORES.forEach((f, i) => {
      mapa[`factor_${String(f.n).padStart(2, "0")}`] = (factores[i] || "0").replace(",", ".");
    });

    try {
      await crearCalificacionManual({
        instrumento: cabecera.instrumento || "LTAM",
        fecha_pago: cabecera.fechaPago || "2025-04-01",
        descripcion: cabecera.descripcion || "DIVIDENDO MANUAL",
        secuencia: Number(cabecera.secuencia) || 100000900,
        tipo_certificado: "CERT_70",
        factores: mapa,
      });
      toast("Calificacion guardada en PostgreSQL");
      go("mant");
    } catch (e) {
      toast(e instanceof Error ? e.message : "error al guardar calificacion");
    }
  };

  return (
    <Win title="Ingreso de factores" extra="Ingreso por montos ☐">
      <CalifHead cabecera={cabecera} />
      <FactorGrid
        kind="factor"
        values={factores}
        invalidUpTo={ok ? 0 : BASE_COUNT}
        onChange={(i, v) => {
          const c = [...factores];
          c[i] = v;
          setFactores(c);
        }}
      />
      <div className={`sum ${ok ? "good" : "bad"}`}>
        Suma F8–F19: {fmt8(suma)}{" "}
        {ok ? "(válida)" : "– supera 1. Corrige los factores 8 a 19 para poder grabar"}
      </div>
      <div className="bar">
        <button className="b p sp" disabled={!ok} onClick={grabar}>
          Grabar
        </button>
        <button className="b" onClick={() => go("mant")}>
          Cancelar
        </button>
      </div>
    </Win>
  );
}
