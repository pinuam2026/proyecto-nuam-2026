"use client";
import { useEffect, useState } from "react";
import { listarAuditoria, type RegistroAuditoria } from "@/lib/api";
import Win from "./Win";

// pantalla de consulta solo lectura de la bitacora inmutable (ley 21.663)
export default function Auditoria({
  go,
  toast,
}: {
  go: (s: string) => void;
  toast: (m: string) => void;
}) {
  const [items, setItems] = useState<RegistroAuditoria[]>([]);
  const [cargando, setCargando] = useState(true);

  const cargar = async () => {
    setCargando(true);
    try {
      const res = await listarAuditoria();
      setItems(res.items);
    } catch (e) {
      toast(e instanceof Error ? e.message : "error al leer auditoria");
    } finally {
      setCargando(false);
    }
  };

  useEffect(() => {
    cargar();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  return (
    <Win title="Bitácora de auditoría inmutable (solo lectura)" extra="Ley 21.663">
      <div className="sum">
        Esta tabla esta protegida en PostgreSQL por el trigger{" "}
        <code>trg_inmutabilidad_auditoria</code>: no permite UPDATE ni DELETE.
      </div>
      <div className="gw" style={{ maxHeight: 340 }}>
        <table>
          <thead>
            <tr>
              <th>ID</th>
              <th>Fecha</th>
              <th>Operación</th>
              <th>Tabla</th>
              <th>IP</th>
              <th>Detalle nuevo</th>
            </tr>
          </thead>
          <tbody>
            {cargando && (
              <tr>
                <td colSpan={6} className="empty">
                  Cargando registros...
                </td>
              </tr>
            )}
            {!cargando &&
              items.map((r) => (
                <tr key={r.id}>
                  <td className="n">{r.id}</td>
                  <td>{r.fecha_evento ? r.fecha_evento.slice(0, 19).replace("T", " ") : ""}</td>
                  <td>
                    <span className="tag">{r.operacion}</span>
                  </td>
                  <td>{r.tabla_afectada}</td>
                  <td>{r.direccion_ip}</td>
                  <td>{JSON.stringify(r.valor_nuevo)}</td>
                </tr>
              ))}
          </tbody>
        </table>
      </div>
      <div className="bar">
        <button className="b" onClick={cargar}>
          Actualizar
        </button>
        <button className="b p sp" onClick={() => go("mant")}>
          Volver al mantenedor
        </button>
      </div>
    </Win>
  );
}
