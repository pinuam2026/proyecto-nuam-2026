// ignacio: cliente http para conectar nuestras pantallas con los endpoints de engelberth en el puerto 4000 o por nginx

export const API_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:4000/api/v1";

export type CalificacionItem = {
  id: string;
  ejercicio: number;
  instrumento: string;
  mercado: string;
  fechaPago: string;
  fechaPagoIso: string;
  descripcion: string;
  secuencia: string;
  tipoCertificado: string;
  estado: string;
  origen: string;
  fuente: string;
  isfut: string;
  factores: Record<string, string>;
};

export type ResultadoCarga = {
  lote_id: string;
  nombre_archivo: string;
  hash_sha256: string;
  estado: string;
  total_filas: number;
  filas_procesadas: number;
  filas_actualizadas: number;
  filas_erroneas: number;
  errores_detalle: { fila: number; error: string }[];
};

export type RegistroAuditoria = {
  id: number;
  tabla_afectada: string;
  registro_id: string;
  operacion: string;
  valor_anterior: Record<string, unknown> | null;
  valor_nuevo: Record<string, unknown> | null;
  direccion_ip: string;
  fecha_evento: string;
};

// paso 1: helper para enviar peticiones json y manejar errores del backend
async function pedir<T>(ruta: string, opciones?: RequestInit): Promise<T> {
  const res = await fetch(`${API_URL}${ruta}`, {
    ...opciones,
    headers: {
      "Content-Type": "application/json",
      ...(opciones?.headers ?? {}),
    },
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.detail || `error http ${res.status}`);
  }
  return res.json();
}

export async function listarCalificaciones(origen?: string, fuente?: string) {
  const params = new URLSearchParams();
  if (origen && origen !== "TODOS") params.set("origen", origen);
  if (fuente && fuente !== "Todas") params.set("fuente", fuente);
  const q = params.toString();
  return pedir<{ total: number; items: CalificacionItem[] }>(
    `/calificaciones/${q ? `?${q}` : ""}`
  );
}

export async function crearCalificacionManual(body: {
  instrumento: string;
  fecha_pago: string;
  descripcion: string;
  secuencia: number;
  tipo_certificado?: string;
  factores: Record<string, string>;
}) {
  return pedir<CalificacionItem>("/calificaciones/", {
    method: "POST",
    body: JSON.stringify(body),
  });
}

export async function editarCalificacion(
  id: string,
  body: { descripcion?: string; motivo?: string; factores?: Record<string, string> }
) {
  return pedir<CalificacionItem>(`/calificaciones/${id}`, {
    method: "PUT",
    body: JSON.stringify(body),
  });
}

export async function eliminarCalificacion(id: string) {
  return pedir<{ message: string; id: string }>(`/calificaciones/${id}`, {
    method: "DELETE",
  });
}

export async function calcularFactoresBackend(valores: Record<string, string>) {
  return pedir<{
    total_base: string;
    suma_factores_base: string;
    valido: boolean;
    mensaje: string;
    factores: Record<string, string>;
  }>("/calculos/factores", {
    method: "POST",
    body: JSON.stringify({ valores }),
  });
}

export async function subirCargaCsv(
  archivo: File,
  tipoCarga: "FACTORES" | "MONTOS"
): Promise<ResultadoCarga> {
  // paso 2: enviar archivo multipart al endpoint de cargas masivas
  const form = new FormData();
  form.append("archivo", archivo);
  form.append("tipo_carga", tipoCarga);
  form.append("tipo_certificado", "CERT_70");

  const res = await fetch(`${API_URL}/cargas-masivas/`, {
    method: "POST",
    body: form,
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.detail || `error al subir csv (${res.status})`);
  }
  return res.json();
}

export async function convertirArchivoACsvLimpio(archivo: File): Promise<Blob> {
  // paso 3: subir pdf o txt desordenado y recibir el csv limpio descargable
  const form = new FormData();
  form.append("archivo", archivo);

  const res = await fetch(`${API_URL}/cargas-masivas/convertir-csv`, {
    method: "POST",
    body: form,
  });
  if (!res.ok) {
    const data = await res.json().catch(() => ({}));
    throw new Error(data.detail || "no se pudo convertir el archivo");
  }
  return res.blob();
}

export async function listarAuditoria() {
  return pedir<{ total: number; items: RegistroAuditoria[] }>("/auditoria/");
}
