
import { useEffect, useRef, useState } from "react";

import VisorPDF from "../components/VisorPDF";
import "../styles/Carga.css";

type CargaProps = {
  archivoA: File | null;
  archivoB: File | null;
  setArchivoA: (archivo: File | null) => void;
  setArchivoB: (archivo: File | null) => void;
  procesarEsquemas: () => Promise<void>;
  procesando: boolean;
  error: string | null;
};

function Carga({
  archivoA,
  archivoB,
  setArchivoA,
  setArchivoB,
  procesarEsquemas,
  procesando,
  error,
}: CargaProps) {
  // Direcciones temporales para visualizar los documentos.
  const [urlA, setUrlA] = useState<string | null>(null);
  const [urlB, setUrlB] = useState<string | null>(null);

  // Controla el documento que se encuentra ampliado.
  const [visorAbierto, setVisorAbierto] = useState<"A" | "B" | null>(
    null
  );

  // Referencias a los selectores de archivos.
  const inputA = useRef<HTMLInputElement>(null);
  const inputB = useRef<HTMLInputElement>(null);

  // Preparar la vista previa del esquema A.
  useEffect(() => {
    if (!archivoA) {
      setUrlA(null);
      return;
    }

    const url = URL.createObjectURL(archivoA);
    setUrlA(url);

    return () => URL.revokeObjectURL(url);
  }, [archivoA]);

  // Preparar la vista previa del esquema B.
  useEffect(() => {
    if (!archivoB) {
      setUrlB(null);
      return;
    }

    const url = URL.createObjectURL(archivoB);
    setUrlB(url);

    return () => URL.revokeObjectURL(url);
  }, [archivoB]);

  // Validar el archivo seleccionado.
  function seleccionarArchivo(
    archivo: File | undefined,
    esquema: "A" | "B"
  ) {
    if (!archivo || procesando) {
      return;
    }

    const esPdf =
      archivo.type === "application/pdf" ||
      archivo.name.toLowerCase().endsWith(".pdf");

    if (!esPdf) {
      alert("Selecciona un archivo PDF.");
      return;
    }

    if (esquema === "A") {
      setArchivoA(archivo);
    } else {
      setArchivoB(archivo);
    }
  }

  return (
    <div className="pantalla-carga">
      <div className="carga-contenedor">

        {/* ESQUEMA A */}
        <section className="carga-columna">
          <h2>Carga el archivo PDF del esquema A:</h2>

          <div className="carga-panel">
            <input
              ref={inputA}
              type="file"
              accept=".pdf,application/pdf"
              className="carga-input-oculto"
              disabled={procesando}
              onChange={(evento) => {
                seleccionarArchivo(
                  evento.target.files?.[0],
                  "A"
                );

                // Permite volver a seleccionar el mismo archivo.
                evento.target.value = "";
              }}
            />

            {urlA ? (
              <>
                <p className="carga-nombre">
                  PDF cargado: {archivoA?.name}
                </p>

                <iframe
                  title="Vista previa del esquema A"
                  src={urlA}
                  className="carga-visor"
                />

                <div className="carga-acciones">
                  <button
                    type="button"
                    onClick={() => inputA.current?.click()}
                    disabled={procesando}
                  >
                    Cambiar archivo
                  </button>

                  <button
                    type="button"
                    className="carga-ampliar"
                    onClick={() => setVisorAbierto("A")}
                    aria-label="Ampliar esquema A"
                  >
                    ⛶
                  </button>
                </div>
              </>
            ) : (
              <button
                type="button"
                className="carga-seleccionar"
                onClick={() => inputA.current?.click()}
                disabled={procesando}
              >
                Seleccionar archivo
              </button>
            )}
          </div>
        </section>

        {/* BOTÓN CENTRAL */}
        <div className="carga-centro">
          <button
            type="button"
            className="carga-procesar"
            onClick={() => void procesarEsquemas()}
            disabled={!archivoA || !archivoB || procesando}
            aria-busy={procesando}
          >
            {procesando ? (
              <>
                Procesando
                <span>esquemas...</span>
              </>
            ) : (
              <>
                Procesar
                <span>esquemas</span>
              </>
            )}
          </button>
        </div>

        {/* ESQUEMA B */}
        <section className="carga-columna">
          <h2>Carga el archivo PDF del esquema B:</h2>

          <div className="carga-panel">
            <input
              ref={inputB}
              type="file"
              accept=".pdf,application/pdf"
              className="carga-input-oculto"
              disabled={procesando}
              onChange={(evento) => {
                seleccionarArchivo(
                  evento.target.files?.[0],
                  "B"
                );

                evento.target.value = "";
              }}
            />

            {urlB ? (
              <>
                <p className="carga-nombre">
                  PDF cargado: {archivoB?.name}
                </p>

                <iframe
                  title="Vista previa del esquema B"
                  src={urlB}
                  className="carga-visor"
                />

                <div className="carga-acciones">
                  <button
                    type="button"
                    onClick={() => inputB.current?.click()}
                    disabled={procesando}
                  >
                    Cambiar archivo
                  </button>

                  <button
                    type="button"
                    className="carga-ampliar"
                    onClick={() => setVisorAbierto("B")}
                    aria-label="Ampliar esquema B"
                  >
                    ⛶
                  </button>
                </div>
              </>
            ) : (
              <button
                type="button"
                className="carga-seleccionar"
                onClick={() => inputB.current?.click()}
                disabled={procesando}
              >
                Seleccionar archivo
              </button>
            )}
          </div>
        </section>
      </div>

      {/* ESTADO DE LA PETICIÓN */}
      <div
        className="carga-mensaje-proceso"
        role={error ? "alert" : "status"}
        aria-live="polite"
      >
        {procesando && (
          <p className="carga-procesando">
            Extrayendo los elementos de ambos esquemas...
          </p>
        )}

        {error && (
          <p className="carga-error">
            {error}
          </p>
        )}
      </div>

      {/* VISORES AMPLIADOS */}
      {visorAbierto === "A" && urlA && (
        <VisorPDF
          url={urlA}
          nombre={archivoA?.name ?? "Esquema A"}
          cerrar={() => setVisorAbierto(null)}
        />
      )}

      {visorAbierto === "B" && urlB && (
        <VisorPDF
          url={urlB}
          nombre={archivoB?.name ?? "Esquema B"}
          cerrar={() => setVisorAbierto(null)}
        />
      )}
    </div>
  );
}

export default Carga;
