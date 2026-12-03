"use client";
import { useEffect, useRef, useState } from "react";
import {
  obtenerEventosEnVivo,
  setTokenSesion,
  type CalificacionItem,
  type ResultadoCarga,
  type SesionUsuario,
} from "@/lib/api";
import { FACTORES } from "@/lib/data";
import Auditoria from "@/components/Auditoria";
import Carga from "@/components/Carga";
import Factores from "@/components/Factores";
import Formato from "@/components/Formato";
import Ingreso, { type CabeceraIngreso } from "@/components/Ingreso";
import Login from "@/components/Login";
import Mantenedor from "@/components/Mantenedor";
import Modificar from "@/components/Modificar";
import Montos from "@/components/Montos";
import Reportes from "@/components/Reportes";
import Resultado from "@/components/Resultado";

type AlertaPush = {
  id: number;
  titulo: string;
  texto: string;
  tipo: "ok" | "warn" | "crit";
};

const PANTALLAS: [string, string, string][] = [
  ["mant", "Mantenedor", "Filtros por origen, fuente y periodo; grilla conectada a PostgreSQL."],
  ["ing", "Ingresar calificación", "Datos mínimos de la nueva calificación tributaria."],
  ["mon", "Ingreso por montos", "Ingresa montos en pesos y calcula factores a 8 decimales en el backend."],
  ["fac", "Ingreso por factores", "Valida que la suma de F8 a F19 no supere 1 antes de grabar en BD."],
  ["mod", "Modificar", "Edita factores de la fila seleccionada dejando trazabilidad en auditoría."],
  ["cf", "Carga por factor", "Sube un CSV por factores o convierte un PDF/TXT a CSV limpio."],
  ["cm", "Carga por monto", "Sube un CSV por montos y calcula factores en el servidor."],
  ["res", "Resultado de carga", "Resumen del último lote procesado y descarga de errores."],
  ["rep", "Reportes", "Resumen operacional por fuente de ingreso y eventos registrados."],
  ["aud", "Auditoría WORM", "Bitácora inmutable de operaciones protegida por trigger en PostgreSQL."],
  ["log", "Acceso / Login", "Inicio de sesión con clave y segundo factor MFA."],
  ["fmt", "Formato de archivo", "Guía de columnas oficiales del CSV de carga masiva."],
];

// ignacio: componente raiz con navegacion libre, login separado y alertas push-up en vivo
export default function Home() {
  const [sesion, setSesion] = useState<SesionUsuario | null>({
    token: "",
    correo: "operador@demo.test",
    rol: "OPERADOR_CORREDORA",
  });
  const [pantalla, setPantalla] = useState("mant");
  const [montos, setMontos] = useState<string[]>(FACTORES.map(() => ""));
  const [factores, setFactores] = useState<string[]>(FACTORES.map(() => "0.00000000"));
  const [seleccionada, setSeleccionada] = useState<CalificacionItem | null>(null);
  const [resultadoCarga, setResultadoCarga] = useState<ResultadoCarga | null>(null);
  const [cabecera, setCabecera] = useState<CabeceraIngreso>({
    instrumento: "COPEC",
    descripcion: "DIVIDENDO DEMO",
    fechaPago: "2025-04-15",
    secuencia: "100000901",
  });
  const [msg, setMsg] = useState("");
  const [alertas, setAlertas] = useState<AlertaPush[]>([]);
  const cursorLogRef = useRef<number>(-1);
  const timer = useRef<ReturnType<typeof setTimeout> | null>(null);

  const pushAlerta = (titulo: string, texto: string, tipo: "ok" | "warn" | "crit") => {
    const id = Date.now() + Math.floor(Math.random() * 1000);
    setAlertas((prev) => [...prev.slice(-3), { id, titulo, texto, tipo }]);
    setTimeout(() => {
      setAlertas((prev) => prev.filter((a) => a.id !== id));
    }, 9000);
  };

  // paso 1: escuchar eventos nuevos del log del servidor para mostrar ventanas push-up en directo
  useEffect(() => {
    if (!sesion) return;
    let activo = true;
    const revisarLogs = async () => {
      try {
        const res = await obtenerEventosEnVivo(cursorLogRef.current);
        if (!activo) return;
        cursorLogRef.current = res.total_lineas;
        res.eventos.forEach((ev) => {
          if (ev.nivel === "CRITICAL") {
            pushAlerta("ALERTA DE SEGURIDAD (WORM)", ev.mensaje, "crit");
          } else if (ev.nivel === "WARNING") {
            pushAlerta("VALIDACION / RECHAZO", ev.mensaje, "warn");
          } else {
            pushAlerta("EVENTO EN VIVO", ev.mensaje, "ok");
          }
        });
      } catch {
        // ignorar si el servidor esta reiniciando
      }
    };
    revisarLogs();
    const idInt = setInterval(revisarLogs, 2500);
    return () => {
      activo = false;
      clearInterval(idInt);
    };
  }, [sesion]);

  const go = (s: string) => {
    setPantalla(s);
    window.scrollTo(0, 0);
  };
  const toast = (m: string) => {
    setMsg(m);
    if (timer.current) clearTimeout(timer.current);
    timer.current = setTimeout(() => setMsg(""), 2600);
  };
  const cerrarSesion = () => {
    setTokenSesion(null);
    setSesion(null);
    setPantalla("mant");
    cursorLogRef.current = -1;
    toast("Sesion cerrada");
  };
  const nota = PANTALLAS.find((p) => p[0] === pantalla)?.[2];

  return (
    <>
      <header>
        <div className="logo">n</div>
        <div style={{ flex: 1 }}>
          <b>nuam</b>
          <br />
          <span>Plataforma de inversiones · Sistema de Calificaciones Tributarias</span>
        </div>
        {sesion && (
          <div style={{ display: "flex", alignItems: "center", gap: 10, fontSize: 13 }}>
            <span>
              {sesion.correo} (<b>{sesion.rol}</b>)
            </span>
            <button className="b" onClick={cerrarSesion}>
              Cerrar sesion
            </button>
          </div>
        )}
      </header>
      {sesion && (
        <nav>
          {PANTALLAS.map(([k, n]) => (
            <button key={k} className={pantalla === k ? "on" : ""} onClick={() => go(k)}>
              {n}
            </button>
          ))}
        </nav>
      )}
      <main>
        {!sesion ? (
          <Login onLogin={(s) => setSesion(s)} toast={toast} />
        ) : (
          <>
            <p className="note">{nota}</p>
            {pantalla === "mant" && (
              <Mantenedor
                go={go}
                toast={toast}
                seleccionada={seleccionada}
                setSeleccionada={setSeleccionada}
              />
            )}
            {pantalla === "ing" && (
              <Ingreso
                go={go}
                cabecera={cabecera}
                setCabecera={setCabecera}
                toast={toast}
              />
            )}
            {pantalla === "mon" && (
              <Montos
                montos={montos}
                setMontos={setMontos}
                setFactores={setFactores}
                cabecera={cabecera}
                go={go}
              />
            )}
            {pantalla === "fac" && (
              <Factores
                factores={factores}
                setFactores={setFactores}
                cabecera={cabecera}
                go={go}
                toast={toast}
              />
            )}
            {pantalla === "mod" && (
              <Modificar seleccionada={seleccionada} go={go} toast={toast} />
            )}
            {pantalla === "cf" && (
              <Carga
                monto={false}
                go={go}
                toast={toast}
                setResultadoCarga={setResultadoCarga}
              />
            )}
            {pantalla === "cm" && (
              <Carga
                monto
                go={go}
                toast={toast}
                setResultadoCarga={setResultadoCarga}
              />
            )}
            {pantalla === "res" && (
              <Resultado resultado={resultadoCarga} go={go} toast={toast} />
            )}
            {pantalla === "rep" && <Reportes go={go} toast={toast} />}
            {pantalla === "aud" && <Auditoria go={go} toast={toast} />}
            {pantalla === "log" && (
              <Login
                onLogin={(s) => {
                  setSesion(s);
                  go("mant");
                }}
                toast={toast}
              />
            )}
            {pantalla === "fmt" && <Formato />}
          </>
        )}
      </main>
      <div className={`toast ${msg ? "show" : ""}`}>{msg}</div>
      {alertas.length > 0 && (
        <div className="push-stack">
          {alertas.map((a) => (
            <div key={a.id} className={`push-card ${a.tipo}`}>
              <div className="push-head">
                <span>{a.titulo}</span>
                <button
                  className="push-close"
                  onClick={() => setAlertas((prev) => prev.filter((x) => x.id !== a.id))}
                >
                  x
                </button>
              </div>
              <div className="push-body">{a.texto}</div>
            </div>
          ))}
        </div>
      )}
    </>
  );
}
