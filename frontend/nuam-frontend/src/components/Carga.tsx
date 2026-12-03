"use client";
import { useRef, useState } from "react";
import {
  convertirArchivoACsvLimpio,
  subirCargaCsv,
  type ResultadoCarga,
} from "@/lib/api";
import Win from "./Win";

type Props = {
  monto: boolean;
  go: (s: string) => void;
  toast: (m: string) => void;
  setResultadoCarga: (r: ResultadoCarga) => void;
};

type FilaPreview = {
  linea: number;
  instrumento: string;
  fecha: string;
  secuencia: string;
  descripcion: string;
  valores: string[];
};

// ignacio: dejo listos los botones de carga csv y conversor pdf/txt para que engelberth los procese en fastapi
export default function Carga({ monto, go, toast, setResultadoCarga }: Props) {
  const [archivo, setArchivo] = useState<File | null>(null);
  const [filas, setFilas] = useState<FilaPreview[]>([]);
  const [subiendo, setSubiendo] = useState(false);
  const [convirtiendo, setConvirtiendo] = useState(false);
  const inputCsvRef = useRef<HTMLInputElement>(null);
  const inputConvRef = useRef<HTMLInputElement>(null);

  const pre = monto ? " monto" : "";

  // paso 1: leer las primeras filas del csv en el navegador para previsualizar
  const alElegirCsv = async (file: File | undefined) => {
    if (!file) return;
    setArchivo(file);
    const texto = await file.text();
    const lineas = texto
      .split(/\r?\n/)
      .map((l) => l.trim())
      .filter(Boolean);
    if (lineas.length < 2) {
      setFilas([]);
      toast("El archivo CSV no tiene filas de datos");
      return;
    }
    const sep = lineas[0].includes(";") ? ";" : ",";
    const preview: FilaPreview[] = lineas.slice(1, 21).map((l, idx) => {
      const c = l.split(sep).map((x) => x.trim());
      return {
        linea: idx + 2,
        instrumento: c[0] || "",
        fecha: c[1] || "",
        descripcion: c[2] || "",
        secuencia: c[3] || "",
        valores: [c[5] || "0", c[6] || "0", c[7] || "0", c[8] || "0"],
      };
    });
    setFilas(preview);
    toast(`Archivo ${file.name} listo (${lineas.length - 1} filas)`);
  };

  // paso 2: enviar csv al backend para validar y guardar en postgresql
  const grabar = async () => {
    if (!archivo) return;
    setSubiendo(true);
    try {
      const res = await subirCargaCsv(archivo, monto ? "MONTOS" : "FACTORES");
      setResultadoCarga(res);
      toast(`Carga finalizada: ${res.estado}`);
      go("res");
    } catch (e) {
      toast(e instanceof Error ? e.message : "error al procesar archivo");
    } finally {
      setSubiendo(false);
    }
  };

  // paso 3: convertir un pdf o txt desordenado a csv limpio y descargarlo al pc
  const convertirYDescargar = async (file: File | undefined) => {
    if (!file) return;
    setConvirtiendo(true);
    try {
      const blob = await convertirArchivoACsvLimpio(file);
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "nuam_limpio.csv";
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      toast("CSV limpio descargado como nuam_limpio.csv");
    } catch (e) {
      toast(e instanceof Error ? e.message : "error al convertir archivo");
    } finally {
      setConvirtiendo(false);
    }
  };

  return (
    <Win title={`Cargar archivo carga por ${monto ? "monto" : "factor"}`}>
      <input
        ref={inputCsvRef}
        type="file"
        accept=".csv"
        style={{ display: "none" }}
        onChange={(e) => alElegirCsv(e.target.files?.[0])}
      />
      <input
        ref={inputConvRef}
        type="file"
        accept=".pdf,.txt,.tsv,.csv"
        style={{ display: "none" }}
        onChange={(e) => convertirYDescargar(e.target.files?.[0])}
      />

      <div className="bar" style={{ margin: "0 0 12px" }}>
        <button className="b p" onClick={() => inputCsvRef.current?.click()}>
          Seleccionar archivo CSV
        </button>
        <button
          className="b"
          disabled={convirtiendo}
          onClick={() => inputConvRef.current?.click()}
        >
          {convirtiendo ? "Convirtiendo..." : "Convertir PDF/TXT a CSV limpio"}
        </button>
        <button className="b" onClick={() => go("fmt")}>
          Ver formato
        </button>
      </div>

      <div className="gw" style={{ maxHeight: 260 }}>
        <table>
          <thead>
            <tr>
              <th>Fila</th>
              <th>Nemo</th>
              <th>Fec. pago</th>
              <th>Sec.</th>
              <th>Descripción</th>
              {[8, 9, 10, 11].map((n) => (
                <th key={n}>
                  F{n}
                  {pre}
                </th>
              ))}
              <th>Estado</th>
            </tr>
          </thead>
          <tbody>
            {filas.length === 0 && (
              <tr>
                <td colSpan={10} className="empty">
                  No hay registros. Selecciona un archivo CSV para previsualizarlo.
                </td>
              </tr>
            )}
            {filas.map((f) => (
              <tr key={f.linea}>
                <td>{f.linea}</td>
                <td>{f.instrumento}</td>
                <td>{f.fecha}</td>
                <td>{f.secuencia}</td>
                <td>{f.descripcion}</td>
                {f.valores.map((x, i) => (
                  <td key={i} className="n">
                    {x}
                  </td>
                ))}
                <td>
                  <span className="tag">Listo</span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="bar">
        <button
          className="b p"
          disabled={!archivo || subiendo}
          onClick={grabar}
        >
          {subiendo ? "Procesando en PostgreSQL..." : "Grabar"}
        </button>
        <button className="b sp" onClick={() => go("mant")}>
          Cancelar
        </button>
      </div>
    </Win>
  );
}
