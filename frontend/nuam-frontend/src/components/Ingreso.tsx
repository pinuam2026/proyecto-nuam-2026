"use client";
import Win from "./Win";

export type CabeceraIngreso = {
  instrumento: string;
  descripcion: string;
  fechaPago: string;
  secuencia: string;
};

type Props = {
  go: (s: string) => void;
  cabecera: CabeceraIngreso;
  setCabecera: (c: CabeceraIngreso) => void;
  toast: (m: string) => void;
};

// paso 1 del ingreso manual: capturar datos minimos de la calificacion
export default function Ingreso({ go, cabecera, setCabecera, toast }: Props) {
  const avanzar = () => {
    if (!cabecera.instrumento.trim() || !cabecera.descripcion.trim() || !cabecera.fechaPago) {
      toast("Completa instrumento, descripcion y fecha de pago");
      return;
    }
    go("mon");
  };

  return (
    <Win title="Ingresar calificación" style={{ maxWidth: 760 }}>
      <div className="row">
        <label>
          Mercado
          <input readOnly value="AC" />
        </label>
        <label>
          Factor de actualización
          <input readOnly value="0" />
        </label>
      </div>
      <div className="row">
        <label>
          Instrumento
          <input
            className="req"
            placeholder="Ej: COPEC"
            value={cabecera.instrumento}
            onChange={(e) =>
              setCabecera({ ...cabecera, instrumento: e.target.value.toUpperCase() })
            }
          />
        </label>
        <label>
          Año
          <input
            readOnly
            value={cabecera.fechaPago ? cabecera.fechaPago.slice(0, 4) : "2025"}
          />
        </label>
      </div>
      <div className="row">
        <label>
          Descripción
          <input
            className="req"
            placeholder="Ej: DIVIDENDO DEFINITIVO"
            value={cabecera.descripcion}
            onChange={(e) => setCabecera({ ...cabecera, descripcion: e.target.value })}
          />
        </label>
        <label className="ck">
          <input type="checkbox" /> Acogido a ISFUT
        </label>
      </div>
      <div className="row">
        <label>
          Fecha pago
          <input
            className="req"
            type="date"
            value={cabecera.fechaPago}
            onChange={(e) => setCabecera({ ...cabecera, fechaPago: e.target.value })}
          />
        </label>
        <label>
          Secuencia evento
          <input
            className="req"
            value={cabecera.secuencia}
            onChange={(e) =>
              setCabecera({ ...cabecera, secuencia: e.target.value.replace(/\D/g, "") })
            }
          />
        </label>
      </div>
      <div className="bar">
        <button className="b sp" onClick={() => go("mant")}>
          Cancelar
        </button>
        <button className="b p" onClick={avanzar}>
          Ingresar
        </button>
      </div>
    </Win>
  );
}
