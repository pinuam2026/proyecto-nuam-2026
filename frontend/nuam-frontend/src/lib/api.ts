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
  creadoEl?: string;
  actualizadoEl?: string;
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

export type ResumenReportes = {
  calificaciones_activas: number;
  lotes_carga: number;
  eventos_auditoria: number;
};

export type SesionUsuario = {
  token: string;
  correo: string;
  rol: string;
};

let _tokenActual: string | null = null;

export function setTokenSesion(token: string | null) {
  _tokenActual = token;
}

// paso 1: helper para enviar peticiones json con token jwt y timeout de 12s
async function pedir<T>(ruta: string, opciones?: RequestInit): Promise<T> {
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(opciones?.headers as Record<string, string> | undefined),
  };
  if (_tokenActual) {
    headers["Authorization"] = `Bearer ${_tokenActual}`;
  }
  const ctrl = new AbortController();
  const timer = setTimeout(() => ctrl.abort(), 12000);
  try {
    const res = await fetch(`${API_URL}${ruta}`, {
      ...opciones,
      headers,
      signal: ctrl.signal,
    });
    if (!res.ok) {
      const data = await res.json().catch(() => ({}));
      throw new Error(data.detail || `error http ${res.status}`);
    }
    return res.json();
  } catch (err) {
    if (err instanceof DOMException && err.name === "AbortError") {
      throw new Error("tiempo de espera agotado al conectar con el backend");
    }
    throw err;
  } finally {
    clearTimeout(timer);
  }
}

export async function loginUsuario(correo: string, password: string) {
  return pedir<{
    mfa_requerido: boolean;
    mfa_token?: string;
    access_token?: string;
  }>("/auth/login", {
    method: "POST",
    body: JSON.stringify({ correo, password }),
  });
}

export async function verificarMfaUsuario(mfa_token: string, codigo_mfa: string) {
  return pedir<{
    access_token: string;
    token_type: string;
    rol: string;
  }>("/auth/mfa/verify", {
    method: "POST",
    body: JSON.stringify({ mfa_token, codigo_mfa }),
  });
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
  // paso 2: enviar archivo multipart al endpoint de cargas masivas con token si existe
  const form = new FormData();
  form.append("archivo", archivo);
  form.append("tipo_carga", tipoCarga);
  form.append("tipo_certificado", "CERT_70");

  const headers: Record<string, string> = {};
  if (_tokenActual) {
    headers["Authorization"] = `Bearer ${_tokenActual}`;
  }

  const res = await fetch(`${API_URL}/cargas-masivas/`, {
    method: "POST",
    headers,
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

export async function obtenerResumenReportes() {
  return pedir<ResumenReportes>("/reportes/resumen");
}

export type EventoVivo = {
  indice: number;
  fecha: string;
  nivel: string;
  modulo: string;
  mensaje: string;
};

export async function obtenerEventosEnVivo(desde: number) {
  return pedir<{ total_lineas: number; eventos: EventoVivo[] }>(
    `/auditoria/eventos-vivo?desde=${desde}`
  );
}
