
import { useEffect, useState } from "react";
import type { EsquemaExtraido } from "../types/esquema";
import VisorPDF from "../components/VisorPDF";
import "../styles/Extraccion.css";

type ExtraccionProps = {
    archivoA: File | null;
    archivoB: File | null;
    esquemaA: EsquemaExtraido | null;
    esquemaB: EsquemaExtraido | null;
};

function Extraccion({
    archivoA,
    archivoB,
    esquemaA,
    esquemaB,
}: ExtraccionProps) {

    // Esquema que se está consultando.
    const [seleccionado, setSeleccionado] = useState<"A" | "B">("A");

    // Dirección temporal para visualizar el PDF.
    const [urlPdf, setUrlPdf] = useState<string | null>(null);

    // Estado del visor PDF ampliado.
    const [visorAbierto, setVisorAbierto] = useState(false);

    // Seleccionar el archivo y los resultados correspondientes.
    const archivo = seleccionado === "A" ? archivoA : archivoB;
    const esquema = seleccionado === "A" ? esquemaA : esquemaB;

    // Preparar la vista previa del PDF.
    useEffect(() => {
        if (!archivo) {
            setUrlPdf(null);
            return;
        }

        const url = URL.createObjectURL(archivo);

        setUrlPdf(url);

        return () => {
            URL.revokeObjectURL(url);
        };
    }, [archivo]);

    return (
        <div className="pantalla-extraccion">

            {/* SELECTOR DE ESQUEMA */}
            <div className="extraccion-cabecera">

                <div className="extraccion-selector">
                    <span>Consultar esquema:</span>

                    <button
                        type="button"
                        className={seleccionado === "A" ? "activo" : ""}
                        onClick={() => {
                            setSeleccionado("A");
                            setVisorAbierto(false);
                        }}
                        aria-pressed={seleccionado === "A"}
                    >
                        A
                    </button>

                    <button
                        type="button"
                        className={seleccionado === "B" ? "activo" : ""}
                        onClick={() => {
                            setSeleccionado("B");
                            setVisorAbierto(false);
                        }}
                        aria-pressed={seleccionado === "B"}
                    >
                        B
                    </button>
                </div>

            </div>

            <div className="extraccion-contenedor">

                {/* PANEL IZQUIERDO: ELEMENTOS EXTRAÍDOS */}
                <aside className="extraccion-panel">

                    <div className="extraccion-panel-titulo">
                        Elementos extraídos
                    </div>

                    <div className="extraccion-panel-contenido">

                        {!archivo ? (

                            <p className="extraccion-mensaje">
                                No se ha seleccionado el PDF del esquema {seleccionado}.
                            </p>

                        ) : !esquema ? (

                            <div className="extraccion-estado">
                                <strong>Extracción pendiente</strong>

                                <p>Archivo: {archivo.name}</p>

                                <p>
                                    Los elementos aparecerán aquí cuando
                                    M-02 procese el documento mediante FastAPI.
                                </p>
                            </div>

                        ) : (

                            <>
                                {/* TOTAL DE RELACIONES */}
                                <p className="extraccion-total">
                                    Relaciones detectadas: {esquema.relaciones.length}
                                </p>

                                {/* RELACIONES Y ATRIBUTOS */}
                                {esquema.relaciones.map((relacion, indice) => (

                                    <details
                                        className="extraccion-relacion"
                                        key={`${relacion.pagina}-${relacion.nombre}-${indice}`}
                                    >
                                        <summary>
                                            Relación {indice + 1}: {relacion.nombre}
                                        </summary>

                                        <div className="extraccion-relacion-detalle">

                                            <strong>Atributos</strong>

                                            {relacion.atributos.length === 0 ? (

                                                <p>No se identificaron atributos.</p>

                                            ) : (

                                                <ul>
                                                    {relacion.atributos.map((atributo, i) => (

                                                        <li key={`${atributo.nombre}-${i}`}>

                                                            {atributo.nombre}

                                                            {atributo.es_pk && (
                                                                <span className="extraccion-etiqueta">
                                                                    Llave primaria
                                                                </span>
                                                            )}

                                                            {atributo.es_fk && (
                                                                <span className="extraccion-etiqueta">
                                                                    Llave foránea
                                                                </span>
                                                            )}

                                                        </li>
                                                    ))}
                                                </ul>

                                            )}

                                        </div>
                                    </details>
                                ))}

                                {/* REFERENCIAS COMPLETAS */}
                                <details className="extraccion-relacion">

                                    <summary>
                                        Referencias ({esquema.dependencias_referenciales.length})
                                    </summary>

                                    <div className="extraccion-relacion-detalle">

                                        {esquema.dependencias_referenciales.length === 0 ? (

                                            <p>No se detectaron referencias completas.</p>

                                        ) : (

                                            <ul>
                                                {esquema.dependencias_referenciales.map(
                                                    (referencia, indice) => (

                                                        <li key={indice}>

                                                            {referencia.relacion_origen ?? "Origen no identificado"}
                                                            .
                                                            {referencia.atributo_origen ?? "Atributo no identificado"}

                                                            {" → "}

                                                            {referencia.relacion_destino ?? "Destino no identificado"}
                                                            .
                                                            {referencia.atributo_destino ?? "Atributo no identificado"}

                                                        </li>

                                                    )
                                                )}
                                            </ul>

                                        )}

                                    </div>
                                </details>

                                {/* DIAGNÓSTICOS */}
                                <details className="extraccion-relacion">

                                    <summary>
                                        Diagnósticos ({esquema.diagnosticos.length})
                                    </summary>

                                    <div className="extraccion-diagnosticos">

                                        {esquema.diagnosticos.length === 0 ? (

                                            <p>No se registraron diagnósticos.</p>

                                        ) : (

                                            esquema.diagnosticos.map((diagnostico, indice) => {

                                                // Alcance del diagnóstico generado por M-02.
                                                const alcance = diagnostico.alcance ?? {};

                                                const relacion =
                                                    typeof alcance.relacion === "string"
                                                        ? alcance.relacion
                                                        : null;

                                                const atributo =
                                                    typeof alcance.atributo === "string"
                                                        ? alcance.atributo
                                                        : null;

                                                const componente =
                                                    typeof alcance.componente === "string"
                                                        ? alcance.componente
                                                        : null;

                                                const pagina =
                                                    typeof alcance.pagina === "number"
                                                        ? alcance.pagina
                                                        : null;

                                                // Identificación del elemento involucrado.
                                                let elemento = "Elemento no especificado";

                                                if (relacion && atributo) {
                                                    elemento = `${relacion}.${atributo}`;
                                                } else if (relacion) {
                                                    elemento = relacion;
                                                } else if (atributo) {
                                                    elemento = atributo;
                                                } else if (componente) {
                                                    elemento = componente;
                                                }

                                                return (
                                                    <div
                                                        className="extraccion-diagnostico"
                                                        key={`${diagnostico.codigo}-${indice}`}
                                                    >

                                                        <div className="extraccion-diagnostico-encabezado">

                                                            <strong>
                                                                {diagnostico.codigo}
                                                            </strong>

                                                            {componente && (
                                                                <span className="extraccion-diagnostico-componente">
                                                                    {componente}
                                                                </span>
                                                            )}

                                                        </div>

                                                        <div className="extraccion-diagnostico-elemento">
                                                            {elemento}
                                                        </div>

                                                        {pagina !== null && (
                                                            <div className="extraccion-diagnostico-pagina">
                                                                Página {pagina}
                                                            </div>
                                                        )}

                                                        <p className="extraccion-diagnostico-descripcion">
                                                            {diagnostico.descripcion}
                                                        </p>

                                                    </div>
                                                );
                                            })

                                        )}

                                    </div>
                                </details>

                            </>
                        )}

                    </div>
                </aside>

                {/* PANEL DERECHO: DOCUMENTO ORIGINAL */}
                <section className="extraccion-visualizacion">

                    <div className="extraccion-visualizacion-titulo">

                        <h2>
                            Esquema relacional {seleccionado}
                        </h2>

                        <button
                            type="button"
                            className="extraccion-ampliar"
                            onClick={() => setVisorAbierto(true)}
                            disabled={!urlPdf}
                            aria-label={`Ampliar esquema ${seleccionado}`}
                        >
                            ⛶ Ampliar
                        </button>

                    </div>

                    <div className="extraccion-documento">

                        {urlPdf ? (

                            <iframe
                                key={urlPdf}
                                src={urlPdf}
                                title={`Esquema relacional ${seleccionado}`}
                                className="extraccion-pdf"
                            />

                        ) : (

                            <div className="extraccion-sin-pdf">
                                No hay un documento PDF para visualizar.
                            </div>

                        )}

                    </div>

                    <div className="extraccion-pie">
                        {archivo?.name ?? "Ningún archivo seleccionado"}
                    </div>

                </section>

            </div>

            {/* VISOR PDF AMPLIADO */}
            {visorAbierto && urlPdf && (

                <VisorPDF
                    url={urlPdf}
                    nombre={archivo?.name ?? `Esquema ${seleccionado}`}
                    cerrar={() => setVisorAbierto(false)}
                />

            )}

        </div>
    );
}

export default Extraccion;
