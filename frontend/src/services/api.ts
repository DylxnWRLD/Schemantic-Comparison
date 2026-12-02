
import type { EsquemaExtraido } from "../types/esquema";

// Dirección del backend durante el desarrollo local.
const API_URL = "http://127.0.0.1:8000";

// Estructura que devuelve FastAPI.
export type ResultadoExtraccion = {
  esquemaA: EsquemaExtraido;
  esquemaB: EsquemaExtraido;
};

// Envía dos PDF al endpoint de extracción.
export async function extraerEsquemas(
  archivoA: File,
  archivoB: File
): Promise<ResultadoExtraccion> {
  const datos = new FormData();

  // Estos nombres coinciden con los parámetros de FastAPI.
  datos.append("archivoA", archivoA);
  datos.append("archivoB", archivoB);

  let respuesta: Response;

  try {
    respuesta = await fetch(`${API_URL}/api/extraer`, {
      method: "POST",
      body: datos,
    });
  } catch {
    throw new Error(
      "No se pudo conectar con FastAPI. Comprueba que el servidor esté iniciado."
    );
  }

  if (!respuesta.ok) {
    let mensaje = "No se pudieron procesar los esquemas.";

    try {
      const error: { detail?: unknown } = await respuesta.json();

      if (typeof error.detail === "string") {
        mensaje = error.detail;
      }
    } catch {
      // Si el servidor no devuelve JSON, usamos el mensaje general.
    }

    throw new Error(mensaje);
  }

  const resultado: unknown = await respuesta.json();

  // Comprobación básica de la respuesta.
  if (
    typeof resultado !== "object" ||
    resultado === null ||
    !("esquemaA" in resultado) ||
    !("esquemaB" in resultado) ||
    !esEsquemaExtraido(resultado.esquemaA) ||
    !esEsquemaExtraido(resultado.esquemaB)
  ) {
    throw new Error(
      "FastAPI devolvió una estructura de extracción inesperada."
    );
  }

  return resultado as ResultadoExtraccion;
}

// Verificación inicial de los campos necesarios para la interfaz.
// No sustituye una validación exhaustiva del JSON.
function esEsquemaExtraido(
  valor: unknown
): valor is EsquemaExtraido {
  if (typeof valor !== "object" || valor === null) {
    return false;
  }

  const esquema = valor as Record<string, unknown>;

  return (
    typeof esquema.documento === "string" &&
    Array.isArray(esquema.relaciones) &&
    Array.isArray(esquema.dependencias_referenciales) &&
    Array.isArray(esquema.referencias_incompletas) &&
    Array.isArray(esquema.diagnosticos)
  );
}
