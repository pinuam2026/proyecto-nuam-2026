"use client";
import type { ResultadoCarga } from "@/lib/api";
import Win from "./Win";

type Props = {
  resultado: ResultadoCarga | null;
  go: (s: string) => void;
  toast: (m: string) => void;
};

// pantalla con el resumen real del lote procesado por el backend
export default function Resultado({ resultado, go, toast }: Props) {
  if (!resultado) {
    return (
      <Win title="Resultado de la carga">
        <p className="empty">Todavia no se ha ejecutado ninguna carga masiva.</p>
        <div className="bar">
          <button className="b p" onClick={() => go("mant")}>
            Volver al mantenedor
          </button>
        </div>
      </Win>
    );
  }

  const descargarErrores = () => {
    // paso 1: armar csv descargable con las filas rechazadas
    const lineas = ["fila;error"];
    resultado.errores_detalle.forEach((e) => {
      lineas.push(`${e.fila};"${e.error.replace(/"/g, "'")}"`);
    });
    const blob = new Blob([lineas.join("\n")], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `errores_${resultado.nombre_archivo}`;
    document.body.appendChild(a);
    a.click();
    a.remove();
    URL.revokeObjectURL(url);
    toast("Archivo de errores descargado");
  };

  return (
    <Win title="Resultado de la carga" extra={resultado.nombre_archivo}>
      <div className="kps">
        <div className="kp">
          Filas leídas<b>{resultado.total_filas}</b>
        </div>
        <div className="kp g">
          Nuevas<b>{resultado.filas_procesadas}</b>
        </div>
        <div className="kp g">
          Actualizadas<b>{resultado.filas_actualizadas}</b>
        </div>
        <div className="kp e">
          Con error<b>{resultado.filas_erroneas}</b>
        </div>
      </div>

      <div className="sum">
        Estado del lote: <b>{resultado.estado}</b> · Hash SHA-256:{" "}
        <code>{resultado.hash_sha256.slice(0, 16)}...</code>
      </div>

      <div className="gw" style={{ maxHeight: 300 }}>
        <table>
          <thead>
            <tr>
              <th>Fila</th>
              <th>Estado</th>
              <th>Detalle</th>
            </tr>
          </thead>
          <tbody>
            {resultado.errores_detalle.length === 0 && (
              <tr>
                <td colSpan={3} className="empty">
                  Todas las filas se procesaron sin errores.
                </td>
              </tr>
            )}
            {resultado.errores_detalle.map((err, i) => (
              <tr key={i}>
                <td>{err.fila}</td>
                <td>
                  <span className="tag e">Error</span>
                </td>
                <td>{err.error}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="bar">
        {resultado.errores_detalle.length > 0 && (
          <button className="b" onClick={descargarErrores}>
            Descargar filas con error
          </button>
        )}
        <button className="b p sp" onClick={() => go("mant")}>
          Volver al mantenedor
        </button>
      </div>
    </Win>
  );
}
