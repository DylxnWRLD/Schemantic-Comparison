
import { useState } from "react";

import Navbar from "./components/Navbar";
import Carga from "./pages/Carga";
import Extraccion from "./pages/Extraccion";

import type { EsquemaExtraido } from "./types/esquema";
import { extraerEsquemas } from "./services/api";

type Pagina = "Carga" | "Extracción";

function App() {
  // Archivos seleccionados.
  const [archivoA, setArchivoA] = useState<File | null>(null);
  const [archivoB, setArchivoB] = useState<File | null>(null);

  // Página actualmente visible.
  const [paginaActual, setPaginaActual] = useState<Pagina>("Carga");

  // Resultados reales recibidos del backend.
  const [esquemaA, setEsquemaA] = useState<EsquemaExtraido | null>(null);
  const [esquemaB, setEsquemaB] = useState<EsquemaExtraido | null>(null);

  // Estado de la petición HTTP.
  const [procesando, setProcesando] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Cuando cambia un PDF, los resultados anteriores ya no son válidos.
  function actualizarArchivoA(archivo: File | null) {
    setArchivoA(archivo);
    setEsquemaA(null);
    setEsquemaB(null);
    setError(null);
  }

  function actualizarArchivoB(archivo: File | null) {
    setArchivoB(archivo);
    setEsquemaA(null);
    setEsquemaB(null);
    setError(null);
  }

  // Ejecuta la extracción utilizando FastAPI.
  async function procesarEsquemas() {
    if (!archivoA || !archivoB || procesando) {
      return;
    }

    setProcesando(true);
    setError(null);

    try {
      const resultado = await extraerEsquemas(archivoA, archivoB);

      // Almacenar la información obtenida de M-02.
      setEsquemaA(resultado.esquemaA);
      setEsquemaB(resultado.esquemaB);

      // Mostrar Extracción solamente cuando la petición finalice.
      setPaginaActual("Extracción");
    } catch (errorDesconocido) {
      const mensaje =
        errorDesconocido instanceof Error
          ? errorDesconocido.message
          : "Ocurrió un error inesperado al procesar los esquemas.";

      setError(mensaje);
    } finally {
      setProcesando(false);
    }
  }

  return (
    <>
      <Navbar
        paginaActual={paginaActual}
        volver={
          paginaActual === "Extracción"
            ? () => setPaginaActual("Carga")
            : undefined
        }
      />

      <main>
        {paginaActual === "Carga" ? (
          <Carga
            archivoA={archivoA}
            archivoB={archivoB}
            setArchivoA={actualizarArchivoA}
            setArchivoB={actualizarArchivoB}
            procesarEsquemas={procesarEsquemas}
            procesando={procesando}
            error={error}
          />
        ) : (
          <Extraccion
            archivoA={archivoA}
            archivoB={archivoB}
            esquemaA={esquemaA}
            esquemaB={esquemaB}
          />
        )}
      </main>
    </>
  );
}

export default App;
