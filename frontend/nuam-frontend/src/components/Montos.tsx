"use client";
import { useState } from "react";
import { calcularFactoresBackend } from "@/lib/api";
import { FACTORES } from "@/lib/data";
import FactorGrid from "./FactorGrid";
import type { CabeceraIngreso } from "./Ingreso";
import Win, { CalifHead } from "./Win";

type Props = {
  montos: string[];
  setMontos: (m: string[]) => void;
  setFactores: (f: string[]) => void;
  cabecera: CabeceraIngreso;
  go: (s: string) => void;
};

// pantalla de calculo por montos usando el motor del backend
export default function Montos({ montos, setMontos, setFactores, cabecera, go }: Props) {
  const [calculado, setCalculado] = useState(false);
  const [msg, setMsg] = useState<{ tipo: string; texto: string }>({
    tipo: "",
    texto: "Ingresa montos y presiona Calcular (el calculo lo hace el backend a 8 decimales).",
  });

  const calcular = async () => {
    // paso 1: armar diccionario de montos f8 a f37 y enviarlo a fastapi
    const payload: Record<string, string> = {};
    FACTORES.forEach((f, i) => {
      payload[`factor_${String(f.n).padStart(2, "0")}`] = montos[i] || "0";
    });

    try {
      const res = await calcularFactoresBackend(payload);
      const nuevos = FACTORES.map(
        (f) => res.factores[`factor_${String(f.n).padStart(2, "0")}`] ?? "0.00000000"
      );
      setFactores(nuevos);
      setMsg({
        tipo: res.valido ? "good" : "bad",
        texto: `Total base (F8-F19): $${res.total_base} | Suma factores: ${res.suma_factores_base} (${res.mensaje})`,
      });
      setCalculado(res.valido);
    } catch (e) {
      setMsg({
        tipo: "bad",
        texto: e instanceof Error ? e.message : "error al calcular montos",
      });
      setCalculado(false);
    }
  };

  return (
    <Win title="Ingreso de montos" extra="Ingreso por montos ✔">
      <CalifHead cabecera={cabecera} />
      <FactorGrid
        kind="monto"
        values={montos}
        placeholder="0"
        onChange={(i, v) => {
          const c = [...montos];
          c[i] = v;
          setMontos(c);
          setCalculado(false);
        }}
      />
      <div className={`sum ${msg.tipo}`}>{msg.texto}</div>
      <div className="bar">
        <button className="b p sp" onClick={calcular}>
          Calcular
        </button>
        <button className="b" disabled={!calculado} onClick={() => go("fac")}>
          Continuar a factores
        </button>
        <button className="b" onClick={() => go("mant")}>
          Cancelar
        </button>
      </div>
    </Win>
  );
}
