"use client";
import { useEffect, useState } from "react";
import {
  listarCalificaciones,
  obtenerResumenReportes,
  type CalificacionItem,
  type ResumenReportes,
} from "@/lib/api";
import Win from "./Win";

// ignacio: pantalla de reportes ejecutivos conectada a /reportes/resumen y /calificaciones/
export default function Reportes({
  go,
  toast,
}: {
  go: (s: string) => void;
  toast: (m: string) => void;
}) {
  const [resumen, setResumen] = useState<ResumenReportes | null>(null);
  const [items, setItems] = useState<CalificacionItem[]>([]);
  const [cargando, setCargando] = useState(true);

  const cargar = async () => {
    setCargando(true);
    try {
      const [r, c] = await Promise.all([
        obtenerResumenReportes(),
        listarCalificaciones(),
      ]);
      setResumen(r);
      setItems(c.items);
    } catch (e) {
      toast(e instanceof Error ? e.message : "error al cargar reportes");
    } finally {
      setCargando(false);
    }
  };

  useEffect(() => {
    cargar();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const manuales = items.filter((i) => i.fuente === "Manual").length;
  const archivo = items.filter((i) => i.fuente === "Archivo").length;
  const sistema = items.filter((i) => i.fuente === "Sistema").length;

  return (
    <Win title="Reportes y Resumen Operacional" extra="Datos en vivo PostgreSQL">
      <div className="kps">
        <div className="kp">
          Calificaciones activas<b>{resumen?.calificaciones_activas ?? "-"}</b>
        </div>
        <div className="kp g">
          Lotes de carga<b>{resumen?.lotes_carga ?? "-"}</b>
        </div>
        <div className="kp">
          Eventos auditoría<b>{resumen?.eventos_auditoria ?? "-"}</b>
        </div>
        <div className="kp">
          Carga por archivo<b>{archivo}</b>
        </div>
      </div>

      <div className="sum">
        Distribución por fuente de ingreso: <b>Manual: {manuales}</b> ·{" "}
        <b>Archivo CSV: {archivo}</b> · <b>Sistema/API: {sistema}</b>
      </div>

      <div className="gw" style={{ maxHeight: 280 }}>
        <table>
          <thead>
            <tr>
              <th>Instrumento</th>
              <th>Certificado</th>
              <th>Fecha pago</th>
              <th>Fuente</th>
              <th>Estado</th>
              <th>Factor-08</th>
              <th>Factor-09</th>
            </tr>
          </thead>
          <tbody>
            {cargando && (
              <tr>
                <td colSpan={7} className="empty">
                  Generando reporte...
                </td>
              </tr>
            )}
            {!cargando &&
              items.map((r) => (
                <tr key={r.id}>
                  <td>{r.instrumento}</td>
                  <td>{r.tipoCertificado}</td>
                  <td>{r.fechaPago}</td>
                  <td>
                    <span className="tag">{r.fuente}</span>
                  </td>
                  <td>{r.estado}</td>
                  <td className="n">{r.factores?.factor_08 ?? "0.00000000"}</td>
                  <td className="n">{r.factores?.factor_09 ?? "0.00000000"}</td>
                </tr>
              ))}
          </tbody>
        </table>
      </div>

      <div className="bar">
        <button className="b" onClick={cargar}>
          Actualizar reporte
        </button>
        <button className="b p sp" onClick={() => go("mant")}>
          Volver al mantenedor
        </button>
      </div>
    </Win>
  );
}
