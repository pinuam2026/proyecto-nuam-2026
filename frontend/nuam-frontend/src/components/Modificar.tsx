"use client";
import { useState } from "react";
import { editarCalificacion, type CalificacionItem } from "@/lib/api";
import { BASE_COUNT, FACTORES, fmt8, toNum } from "@/lib/data";
import FactorGrid from "./FactorGrid";
import Win from "./Win";

type Props = {
  seleccionada: CalificacionItem | null;
  go: (s: string) => void;
  toast: (m: string) => void;
};

// pantalla para editar una calificacion existente dejando auditoria
export default function Modificar({ seleccionada, go, toast }: Props) {
  const [vals, setVals] = useState<string[]>(() =>
    FACTORES.map((f) => {
      const k = `factor_${String(f.n).padStart(2, "0")}`;
      return seleccionada?.factores?.[k] ?? "0.00000000";
    })
  );
  const [motivo, setMotivo] = useState("ajuste de factores en revision");

  if (!seleccionada) {
    return (
      <Win title="Modificar calificación tributaria">
        <p className="empty">Primero selecciona una fila en el Mantenedor.</p>
        <div className="bar">
          <button className="b p" onClick={() => go("mant")}>
            Volver al mantenedor
          </button>
        </div>
      </Win>
    );
  }

  const suma = vals.slice(0, BASE_COUNT).reduce((a, v) => a + toNum(v), 0);
  const ok = suma <= 1.00000001;

  const guardar = async () => {
    const mapa: Record<string, string> = {};
    FACTORES.forEach((f, i) => {
      mapa[`factor_${String(f.n).padStart(2, "0")}`] = (vals[i] || "0").replace(",", ".");
    });
    try {
      await editarCalificacion(seleccionada.id, { motivo, factores: mapa });
      toast("Calificacion modificada y registrada en auditoria");
      go("mant");
    } catch (e) {
      toast(e instanceof Error ? e.message : "error al modificar");
    }
  };

  return (
    <Win title="Modificar calificación tributaria">
      <div className="row">
        <label>
          Mercado
          <input readOnly value={seleccionada.mercado} />
        </label>
        <label>
          Instrumento
          <input readOnly value={seleccionada.instrumento} />
        </label>
        <label>
          Fecha pago
          <input readOnly value={seleccionada.fechaPago} />
        </label>
        <label>
          Secuencia
          <input readOnly value={seleccionada.secuencia} />
        </label>
        <label>
          Motivo de cambio
          <input
            className="req"
            value={motivo}
            onChange={(e) => setMotivo(e.target.value)}
          />
        </label>
      </div>
      <FactorGrid
        kind="factor"
        values={vals}
        invalidUpTo={ok ? 0 : BASE_COUNT}
        onChange={(i, v) => {
          const c = [...vals];
          c[i] = v;
          setVals(c);
        }}
      />
      <div className={`sum ${ok ? "good" : "bad"}`}>
        Suma F8–F19: {fmt8(suma)} {ok ? "(válida)" : "– supera 1"}
      </div>
      <div className="bar">
        <button className="b sp" onClick={() => go("mant")}>
          Cancelar
        </button>
        <button className="b p" disabled={!ok} onClick={guardar}>
          Guardar cambios
        </button>
      </div>
    </Win>
  );
}
