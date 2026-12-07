
import type { EsquemaExtraido } from "../types/esquema";
import type { GrafoSerializado } from "../types/grafo";
import type { ResultadoComparacion } from "../types/comparacion";

const API_URL = "http://127.0.0.1:8000";

export type ResultadoExtraccion = {
  esquemaA: EsquemaExtraido;
  esquemaB: EsquemaExtraido;
  grafoA: GrafoSerializado;
  grafoB: GrafoSerializado;
};

function esObjeto(
  valor: unknown
): valor is Record<string, unknown> {
  return (
    typeof valor === "object" &&
    valor !== null &&
    !Array.isArray(valor)
  );
}

function esEsquemaExtraido(
  valor: unknown
): valor is EsquemaExtraido {
  if (!esObjeto(valor)) {
    return false;
  }

  return (
    typeof valor.documento === "string" &&
    Array.isArray(valor.relaciones) &&
    Array.isArray(valor.dependencias_referenciales) &&
    Array.isArray(valor.referencias_incompletas) &&
    Array.isArray(valor.diagnosticos)
  );
}

function esGrafoSerializado(
  valor: unknown
): valor is GrafoSerializado {
  if (!esObjeto(valor)) {
    return false;
  }

  return (
    valor.directed === true &&
    valor.multigraph === true &&
    esObjeto(valor.graph) &&
    Array.isArray(valor.nodes) &&
    Array.isArray(valor.edges)
  );
}

function esResultadoComparacion(
  valor: unknown
): valor is ResultadoComparacion {
  if (!esObjeto(valor)) {
    return false;
  }

  const correspondencias = valor.C_cons;
  const sinCorrespondencia = valor.SC;
  const inciertas = valor.I_comp;
  const evidencias = valor.E_comp;
  const taxonomia = valor.clasificaciones_taxonomia;

  if (
    !esObjeto(correspondencias) ||
    !esObjeto(sinCorrespondencia) ||
    !esObjeto(inciertas) ||
    !esObjeto(evidencias) ||
    !esObjeto(taxonomia)
  ) {
    return false;
  }

  return (
    valor.fase === 6 &&
    Array.isArray(correspondencias.relaciones) &&
    Array.isArray(correspondencias.atributos) &&
    Array.isArray(correspondencias.referencias) &&
    Array.isArray(valor.D_cons) &&
    Array.isArray(sinCorrespondencia.sin_correspondencia_consolidada_a) &&
    Array.isArray(sinCorrespondencia.sin_correspondencia_consolidada_b) &&
    Array.isArray(inciertas.relaciones) &&
    Array.isArray(inciertas.atributos) &&
    esObjeto(inciertas.busqueda_relaciones) &&
    typeof evidencias.candidatas_relaciones === "number" &&
    typeof evidencias.candidatas_atributos === "number" &&
    Array.isArray(valor.D_A) &&
    Array.isArray(valor.D_B) &&
    (valor.SimG === null || typeof valor.SimG === "number") &&
    Array.isArray(taxonomia.correspondencias) &&
    Array.isArray(taxonomia.divergencias) &&
    Array.isArray(taxonomia.sin_correspondencia) &&
    Array.isArray(taxonomia.pendientes) &&
    typeof valor.estado === "string"
  );
}

function esResultadoExtraccion(
  valor: unknown
): valor is ResultadoExtraccion {
  if (!esObjeto(valor)) {
    return false;
  }

  return (
    esEsquemaExtraido(valor.esquemaA) &&
    esEsquemaExtraido(valor.esquemaB) &&
    esGrafoSerializado(valor.grafoA) &&
    esGrafoSerializado(valor.grafoB)
  );
}

export async function extraerEsquemas(
  archivoA: File,
  archivoB: File,
  signal?: AbortSignal
): Promise<ResultadoExtraccion> {
  const datos = new FormData();

  datos.append("archivoA", archivoA);
  datos.append("archivoB", archivoB);

  let respuesta: Response;

  try {
    respuesta = await fetch(`${API_URL}/api/extraer`, {
      method: "POST",
      body: datos,
      signal,
    });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw new Error(
      "No se pudo conectar con FastAPI. Comprueba que el servidor esté iniciado."
    );
  }

  if (!respuesta.ok) {
    let mensaje = "No se pudieron procesar los esquemas.";

    try {
      const error: unknown = await respuesta.json();

      if (
        esObjeto(error) &&
        typeof error.detail === "string"
      ) {
        mensaje = error.detail;
      }
    } catch {
      // Mantener el mensaje general.
    }

    throw new Error(mensaje);
  }

  let resultado: unknown;

  try {
    resultado = await respuesta.json();
  } catch {
    throw new Error(
      "FastAPI no devolvió una respuesta JSON válida."
    );
  }

  if (!esResultadoExtraccion(resultado)) {
    throw new Error(
      "La respuesta de FastAPI no contiene los esquemas y grafos esperados."
    );
  }

  return resultado;
}


export async function compararEsquemas(
  grafoA: GrafoSerializado,
  grafoB: GrafoSerializado,
  signal?: AbortSignal
): Promise<ResultadoComparacion> {
  let respuesta: Response;
  try {
    respuesta = await fetch(`${API_URL}/api/comparar`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ grafoA, grafoB }),
      signal,
    });
  } catch (error) {
    if (signal?.aborted) throw error;
    throw new Error("No se pudo conectar con FastAPI.");
  }
  if (!respuesta.ok) {
    let mensaje = "No se pudo completar la comparación.";
    try {
      const error: unknown = await respuesta.json();
      if (esObjeto(error) && typeof error.detail === "string") mensaje = error.detail;
    } catch { /* Conservamos el mensaje general. */ }
    throw new Error(mensaje);
  }
  let resultado: unknown;
  try {
    resultado = await respuesta.json();
  } catch {
    throw new Error("FastAPI no devolvió una comparación JSON válida.");
  }
  if (!esResultadoComparacion(resultado)) {
    throw new Error("La respuesta de M-04 no tiene la estructura esperada.");
  }
  return resultado;
}


// Cada línea NDJSON es enviada por FastAPI al iniciar/terminar una operación real.
export type EventoProgreso = {
  tipo: "inicio" | "completado";
  paso: string;
};

type EventoServidor =
  | EventoProgreso
  | { tipo: "resultado"; datos: unknown }
  | { tipo: "error"; mensaje: string };

async function consumirProgreso<T>(
  url: string,
  opciones: RequestInit,
  validar: (dato: unknown) => dato is T,
  alProgreso: (evento: EventoProgreso) => void,
): Promise<T> {
  let respuesta: Response;
  try {
    respuesta = await fetch(url, opciones);
  } catch (error) {
    if (opciones.signal?.aborted) throw error;
    throw new Error("No se pudo conectar con FastAPI.");
  }
  if (!respuesta.ok) {
    let mensaje = `Error HTTP ${respuesta.status}`;
    try {
      const dato: unknown = await respuesta.json();
      if (esObjeto(dato) && typeof dato.detail === "string") mensaje = dato.detail;
    } catch { /* conservar mensaje */ }
    throw new Error(mensaje);
  }
  if (!respuesta.body) throw new Error("La respuesta no admite lectura progresiva.");

  const lector = respuesta.body.getReader();
  const decodificador = new TextDecoder();
  let pendiente = "";
  let resultado: T | undefined;
  const procesarLinea = (linea: string) => {
    if (!linea.trim()) return;
    const valor: unknown = JSON.parse(linea);
    if (!esObjeto(valor) || typeof valor.tipo !== "string") {
      throw new Error("Evento de progreso inválido.");
    }
    if (valor.tipo === "inicio" || valor.tipo === "completado") {
      if (typeof valor.paso !== "string") throw new Error("Paso de progreso inválido.");
      alProgreso({ tipo: valor.tipo, paso: valor.paso });
    } else if (valor.tipo === "error") {
      throw new Error(typeof valor.mensaje === "string" ? valor.mensaje : "Error de procesamiento.");
    } else if (valor.tipo === "resultado") {
      if (!validar(valor.datos)) throw new Error("El resultado del backend no tiene la estructura esperada.");
      resultado = valor.datos;
    } else {
      throw new Error("Tipo de evento desconocido.");
    }
  };
  try {
    while (true) {
      const { done, value } = await lector.read();
      if (done) break;
      pendiente += decodificador.decode(value, { stream: true });
      let fin: number;
      while ((fin = pendiente.indexOf("\n")) >= 0) {
        procesarLinea(pendiente.slice(0, fin));
        pendiente = pendiente.slice(fin + 1);
      }
    }
    pendiente += decodificador.decode();
    if (pendiente.trim()) procesarLinea(pendiente);
  } finally {
    lector.releaseLock();
  }
  if (resultado === undefined) throw new Error("La conexión terminó sin entregar el resultado.");
  return resultado;
}

export function extraerEsquemasConProgreso(
  archivoA: File, archivoB: File,
  alProgreso: (evento: EventoProgreso) => void,
  signal?: AbortSignal,
): Promise<ResultadoExtraccion> {
  const datos = new FormData();
  datos.append("archivoA", archivoA);
  datos.append("archivoB", archivoB);
  return consumirProgreso(
    `${API_URL}/api/extraer/progreso`,
    { method: "POST", body: datos, signal },
    esResultadoExtraccion, alProgreso,
  );
}

export function compararEsquemasConProgreso(
  grafoA: GrafoSerializado, grafoB: GrafoSerializado,
  alProgreso: (evento: EventoProgreso) => void,
  signal?: AbortSignal,
): Promise<ResultadoComparacion> {
  return consumirProgreso(
    `${API_URL}/api/comparar/progreso`,
    {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ grafoA, grafoB }), signal
    },
    esResultadoComparacion, alProgreso,
  );
}
