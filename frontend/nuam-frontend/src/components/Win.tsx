import type { ReactNode } from "react";
import type { CabeceraIngreso } from "./Ingreso";

// contenedor tipo ventana para mantener el diseno uniforme
export default function Win({
  title,
  extra,
  children,
  className,
  style,
}: {
  title: string;
  extra?: string;
  children: ReactNode;
  className?: string;
  style?: React.CSSProperties;
}) {
  return (
    <div className={`win ${className ?? ""}`} style={style}>
      <div className="wh">
        <h2>{title}</h2>
        <span>{extra}</span>
      </div>
      <div className="wb">{children}</div>
    </div>
  );
}

// cabecera reutilizable para mostrar los datos de la calificacion en curso
export function CalifHead({ cabecera }: { cabecera?: CabeceraIngreso }) {
  const items: [string, string][] = [
    ["Mercado", "AC"],
    ["Instrumento", cabecera?.instrumento || "LTAM"],
    ["Fecha pago", cabecera?.fechaPago || "2025-04-01"],
    ["Secuencia evento", cabecera?.secuencia || "100000900"],
    ["Año", cabecera?.fechaPago ? cabecera.fechaPago.slice(0, 4) : "2025"],
    ["Descripción", cabecera?.descripcion || "DIVIDENDO MANUAL"],
  ];
  return (
    <div className="row">
      {items.map(([l, v]) => (
        <label key={l}>
          {l}
          <input readOnly value={v} />
        </label>
      ))}
    </div>
  );
}
