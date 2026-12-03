"use client";
import { useEffect, useState } from "react";
import { FACTORES } from "@/lib/data";
import {
  eliminarCalificacion,
  listarCalificaciones,
  type CalificacionItem,
} from "@/lib/api";
import Win from "./Win";

type Props = {
  go: (s: string) => void;
  toast: (m: string) => void;
  seleccionada: CalificacionItem | null;
  setSeleccionada: (c: CalificacionItem | null) => void;
};

// ignacio: pantalla principal del mantenedor, aca dejo los botones y filtros conectados al backend de engelberth
export default function Mantenedor({
  go,
  toast,
  seleccionada,
  setSeleccionada,
}: Props) {
  const [datos, setDatos] = useState<CalificacionItem[]>([]);
  const [origen, setOrigen] = useState("TODOS");
  const [fuente, setFuente] = useState("Todas");
  const [cargando, setCargando] = useState(true);
  const [confirmar, setConfirmar] = useState(false);

  // paso 1: cargar calificaciones desde fastapi al abrir o buscar
  const cargar = async (ori = origen, fte = fuente) => {
    setCargando(true);
    try {
      const res = await listarCalificaciones(ori, fte);
      setDatos(res.items);
    } catch (e) {
      toast(e instanceof Error ? e.message : "error al cargar datos");
    } finally {
      setCargando(false);
    }
  };

  useEffect(() => {
    cargar();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const limpiar = () => {
    setOrigen("TODOS");
    setFuente("Todas");
    setSeleccionada(null);
    cargar("TODOS", "Todas");
  };

  const buscar = () => {
    setSeleccionada(null);
    cargar(origen, fuente);
  };

  // paso 2: anular calificacion en base de datos y registrar en auditoria
  const eliminar = async () => {
    if (!seleccionada) return;
    try {
      await eliminarCalificacion(seleccionada.id);
      setSeleccionada(null);
      setConfirmar(false);
      toast("Calificacion anulada y registrada en auditoria");
      cargar();
    } catch (e) {
      toast(e instanceof Error ? e.message : "no se pudo eliminar");
    }
  };

  return (
    <>
      <Win title="Calificaciones tributarias">
        <div className="row">
          <label>
            Mercado
            <select>
              <option>ACCIONES</option>
              <option>CFI</option>
              <option>FONDOS MUTUOS</option>
            </select>
          </label>
          <label>
            Origen
            <select value={origen} onChange={(e) => setOrigen(e.target.value)}>
              <option>TODOS</option>
              <option>CORREDOR</option>
              <option>SISTEMA</option>
            </select>
          </label>
          <label>
            Fuente de ingreso
            <select value={fuente} onChange={(e) => setFuente(e.target.value)}>
              <option>Todas</option>
              <option>Manual</option>
              <option>Archivo</option>
              <option>Sistema</option>
            </select>
          </label>
          <label>
            Periodo comercial
            <select>
              <option>2025</option>
              <option>2024</option>
              <option>2023</option>
            </select>
          </label>
          <button className="b p" onClick={buscar}>
            Buscar
          </button>
          <button className="b" onClick={limpiar}>
            Limpiar
          </button>
        </div>

        <div className="gw">
          <table>
            <thead>
              <tr>
                <th>Ejercicio</th>
                <th>Instrumento</th>
                <th>Fecha pago</th>
                <th>Descripción</th>
                <th>Sec. evento</th>
                <th>Factor actualiz.</th>
                {FACTORES.slice(0, 6).map((f) => (
                  <th key={f.n}>Factor-{f.n}</th>
                ))}
                <th>…</th>
                <th>Acogido ISFUT</th>
                <th>Origen</th>
                <th>Fuente de ingreso</th>
              </tr>
            </thead>
            <tbody>
              {cargando && (
                <tr>
                  <td colSpan={16} className="empty">
                    Cargando calificaciones desde PostgreSQL...
                  </td>
                </tr>
              )}
              {!cargando && datos.length === 0 && (
                <tr>
                  <td colSpan={16} className="empty">
                    No hay registros.
                  </td>
                </tr>
              )}
              {!cargando &&
                datos.map((r) => (
                  <tr
                    key={r.id}
                    className={seleccionada?.id === r.id ? "sel" : ""}
                    onClick={() => setSeleccionada(r)}
                  >
                    <td className="n">{r.ejercicio}</td>
                    <td>{r.instrumento}</td>
                    <td>{r.fechaPago}</td>
                    <td>{r.descripcion}</td>
                    <td>{r.secuencia}</td>
                    <td className="n">0</td>
                    {FACTORES.slice(0, 6).map((f) => {
                      const k = `factor_${String(f.n).padStart(2, "0")}`;
                      return (
                        <td key={f.n} className="n">
                          {r.factores?.[k] ?? "0.00000000"}
                        </td>
                      );
                    })}
                    <td>…</td>
                    <td>{r.isfut}</td>
                    <td>{r.origen}</td>
                    <td>
                      <span className="tag">{r.fuente}</span>
                    </td>
                  </tr>
                ))}
            </tbody>
          </table>
        </div>

        <div className="pg">
          <span>Página 1</span>
          <span>
            {datos.length
              ? `Elementos mostrados 1 - ${datos.length} de ${datos.length}`
              : "No hay registros"}
          </span>
        </div>

        <div className="bar">
          <button className="b p" onClick={() => go("ing")}>
            Ingresar
          </button>
          <button
            className="b"
            disabled={!seleccionada}
            onClick={() => go("mod")}
          >
            Modificar
          </button>
          <button
            className="b"
            disabled={!seleccionada}
            onClick={() => setConfirmar(true)}
          >
            Eliminar
          </button>
          <button className="b" onClick={() => go("cf")}>
            Carga por factor
          </button>
          <button className="b" onClick={() => go("cm")}>
            Carga por monto
          </button>
          <button className="b sp" onClick={() => go("aud")}>
            Ver Auditoría
          </button>
        </div>
      </Win>

      {confirmar && seleccionada && (
        <div className="mo">
          <Win title="Eliminar calificación" className="dlg">
            <p>
              Vas a anular la calificación de <b>{seleccionada.instrumento}</b>{" "}
              con fecha de pago <b>{seleccionada.fechaPago}</b> (secuencia{" "}
              {seleccionada.secuencia}).
            </p>
            <p style={{ color: "var(--mut)" }}>
              Esta acción queda registrada en la tabla inmutable de auditoría.
            </p>
            <div className="bar">
              <button className="b sp" onClick={() => setConfirmar(false)}>
                Cancelar
              </button>
              <button className="b p" onClick={eliminar}>
                Confirmar anulación
              </button>
            </div>
          </Win>
        </div>
      )}
    </>
  );
}
