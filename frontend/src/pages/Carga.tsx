
import { useEffect, useRef, useState } from "react";
import VisorPDF from "../components/VisorPDF";
import "../styles/Carga.css";

// Datos que recibimos desde App.tsx
type CargaProps = {
    archivoA: File | null;
    archivoB: File | null;
    setArchivoA: (archivo: File | null) => void;
    setArchivoB: (archivo: File | null) => void;
};

function Carga({
    archivoA,
    archivoB,
    setArchivoA,
    setArchivoB,
}: CargaProps) {
    const [urlA, setUrlA] = useState<string | null>(null);
    const [urlB, setUrlB] = useState<string | null>(null);

    const [visorAbierto, setVisorAbierto] =
        useState<"A" | "B" | null>(null);

    const inputA = useRef<HTMLInputElement>(null);
    const inputB = useRef<HTMLInputElement>(null);

    // Crear y liberar la dirección temporal del PDF A
    useEffect(() => {
        if (!archivoA) {
            setUrlA(null);
            return;
        }

        const url = URL.createObjectURL(archivoA);
        setUrlA(url);

        return () => URL.revokeObjectURL(url);
    }, [archivoA]);

    // Crear y liberar la dirección temporal del PDF B
    useEffect(() => {
        if (!archivoB) {
            setUrlB(null);
            return;
        }

        const url = URL.createObjectURL(archivoB);
        setUrlB(url);

        return () => URL.revokeObjectURL(url);
    }, [archivoB]);

    function seleccionarArchivo(
        archivo: File | undefined,
        esquema: "A" | "B"
    ) {
        if (!archivo) return;

        if (
            archivo.type !== "application/pdf" &&
            !archivo.name.toLowerCase().endsWith(".pdf")
        ) {
            alert("Selecciona un archivo PDF.");
            return;
        }

        if (esquema === "A") {
            setArchivoA(archivo);
        } else {
            setArchivoB(archivo);
        }
    }

    function procesarEsquemas() {
        if (!archivoA || !archivoB) return;

        alert(
            "Los archivos están listos. La conexión con FastAPI se implementará posteriormente."
        );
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
                            onChange={(evento) =>
                                seleccionarArchivo(evento.target.files?.[0], "A")
                            }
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
                        onClick={procesarEsquemas}
                        disabled={!archivoA || !archivoB}
                    >
                        Procesar
                        <span>esquemas</span>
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
                            onChange={(evento) =>
                                seleccionarArchivo(evento.target.files?.[0], "B")
                            }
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
                            >
                                Seleccionar archivo
                            </button>
                        )}
                    </div>
                </section>
            </div>

            {/* VISOR AMPLIADO */}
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
