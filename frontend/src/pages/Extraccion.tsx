
import { useEffect, useState } from "react";

import type { EsquemaExtraido } from "../types/esquema";
import type { GrafoSerializado } from "../types/grafo";

import VisorPDF from "../components/VisorPDF";
import EsquemaReconstruido from "../components/EsquemaReconstruido";

import "../styles/Extraccion.css";

type ExtraccionProps = {
    archivoA: File | null;
    archivoB: File | null;
    esquemaA: EsquemaExtraido | null;
    esquemaB: EsquemaExtraido | null;
    grafoA: GrafoSerializado | null;
    grafoB: GrafoSerializado | null;
    confirmarExtraccion: () => void;
};

type Vista = "original" | "reconstruido";

function Extraccion({
    archivoA,
    archivoB,
    esquemaA,
    esquemaB,
    grafoA,
    grafoB,
    confirmarExtraccion,
}: ExtraccionProps) {
    // Esquema seleccionado.
    const [seleccionado, setSeleccionado] =
        useState<"A" | "B">("A");

    // Tipo de visualización.
    const [vista, setVista] =
        useState<Vista>("reconstruido");

    // Vista previa del PDF.
    const [urlPdf, setUrlPdf] =
        useState<string | null>(null);

    const [visorAbierto, setVisorAbierto] =
        useState(false);

    // Datos que corresponden al esquema seleccionado.
    const archivo =
        seleccionado === "A" ? archivoA : archivoB;

    const esquema =
        seleccionado === "A" ? esquemaA : esquemaB;

    const grafo =
        seleccionado === "A" ? grafoA : grafoB;

    // Controlar la ventana de confirmación.
    const [mostrarConfirmacion, setMostrarConfirmacion] =
        useState(false);

    function aceptarConfirmacion() {
        setMostrarConfirmacion(false);
        confirmarExtraccion();
    }


    // Crear la URL temporal del documento.
    useEffect(() => {
        if (!archivo) {
            setUrlPdf(null);
            return;
        }

        const url = URL.createObjectURL(archivo);
        setUrlPdf(url);

        return () => URL.revokeObjectURL(url);
    }, [archivo]);

    function cambiarEsquema(nuevo: "A" | "B") {
        setSeleccionado(nuevo);
        setVisorAbierto(false);
    }

    return (
        <div className="pantalla-extraccion">

            {/* SELECTOR DE ESQUEMA */}
            <div className="extraccion-cabecera">
                <div className="extraccion-selector">
                    <span>Consultar esquema:</span>

                    <button
                        type="button"
                        className={seleccionado === "A" ? "activo" : ""}
                        onClick={() => cambiarEsquema("A")}
                        aria-pressed={seleccionado === "A"}
                    >
                        A
                    </button>

                    <button
                        type="button"
                        className={seleccionado === "B" ? "activo" : ""}
                        onClick={() => cambiarEsquema("B")}
                        aria-pressed={seleccionado === "B"}
                    >
                        B
                    </button>
                </div>
            </div>

            <div className="extraccion-contenedor">

                {/* PANEL IZQUIERDO */}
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
                                    Los elementos aparecerán cuando M-02
                                    procese el documento.
                                </p>
                            </div>
                        ) : (
                            <>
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

                                                            {!atributo.es_fk &&
                                                                atributo.es_cursiva && (
                                                                    <span className="extraccion-etiqueta">
                                                                        Cursiva sin FK confirmada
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
                                        Referencias (
                                        {esquema.dependencias_referenciales.length})
                                    </summary>

                                    <div className="extraccion-relacion-detalle">
                                        {esquema.dependencias_referenciales.length === 0 ? (
                                            <p>No se detectaron referencias completas.</p>
                                        ) : (
                                            <ul>
                                                {esquema.dependencias_referenciales.map(
                                                    (referencia, indice) => (
                                                        <li key={indice}>
                                                            {referencia.relacion_origen ??
                                                                "Origen no identificado"}
                                                            .
                                                            {referencia.atributo_origen ??
                                                                "Atributo no identificado"}
                                                            {" → "}
                                                            {referencia.relacion_destino ??
                                                                "Destino no identificado"}
                                                            .
                                                            {referencia.atributo_destino ??
                                                                "Atributo no identificado"}
                                                        </li>
                                                    )
                                                )}
                                            </ul>
                                        )}
                                    </div>
                                </details>

                                {/* REFERENCIAS INCOMPLETAS */}
                                <details className="extraccion-relacion">
                                    <summary>
                                        Referencias incompletas (
                                        {esquema.referencias_incompletas.length})
                                    </summary>

                                    <div className="extraccion-relacion-detalle">
                                        {esquema.referencias_incompletas.length === 0 ? (
                                            <p>No se registraron referencias incompletas.</p>
                                        ) : (
                                            <ul>
                                                {esquema.referencias_incompletas.map(
                                                    (referencia, indice) => (
                                                        <li key={indice}>
                                                            {referencia.relacion_origen ??
                                                                "Origen no identificado"}
                                                            .
                                                            {referencia.atributo_origen ??
                                                                "Atributo no identificado"}
                                                            {" → "}
                                                            {referencia.relacion_destino ??
                                                                "Destino no identificado"}
                                                            .
                                                            {referencia.atributo_destino ??
                                                                "Atributo no identificado"}
                                                            {" · Página "}
                                                            {referencia.pagina}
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
                                                            <strong>{diagnostico.codigo}</strong>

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

                {/* PANEL DERECHO */}
                <section className="extraccion-visualizacion">

                    <div className="extraccion-visualizacion-titulo">
                        <h2>Esquema relacional {seleccionado}</h2>

                        <button
                            type="button"
                            className="extraccion-ampliar"
                            onClick={() => setVisorAbierto(true)}
                            disabled={!urlPdf || vista !== "original"}
                        >
                            ⛶ Ampliar PDF
                        </button>
                    </div>

                    {/* SELECTOR DE REPRESENTACIÓN */}
                    <div
                        className="extraccion-selector-vista"
                        aria-label="Tipo de visualización"
                    >
                        <button
                            type="button"
                            className={vista === "reconstruido" ? "activo" : ""}
                            onClick={() => setVista("reconstruido")}
                            aria-pressed={vista === "reconstruido"}
                        >
                            Reconstruido
                        </button>

                        <button
                            type="button"
                            className={vista === "original" ? "activo" : ""}
                            onClick={() => setVista("original")}
                            aria-pressed={vista === "original"}
                        >
                            Original (PDF)
                        </button>
                    </div>

                    <div className="extraccion-documento">
                        {vista === "original" ? (
                            urlPdf ? (
                                <iframe
                                    src={urlPdf}
                                    title={`PDF original del esquema ${seleccionado}`}
                                    className="extraccion-pdf"
                                />
                            ) : (
                                <div className="extraccion-sin-pdf">
                                    No hay un documento PDF para visualizar.
                                </div>
                            )
                        ) : grafo ? (
                            <EsquemaReconstruido
                                key={seleccionado}
                                grafo={grafo}
                            />
                        ) : (
                            <div className="extraccion-sin-pdf">
                                La reconstrucción del esquema todavía no está disponible.
                            </div>
                        )}
                    </div>

                    <div className="extraccion-pie">
                        {archivo?.name ?? "Ningún archivo seleccionado"}
                    </div>


                    <div className="extraccion-confirmacion">
                        <button
                            type="button"
                            className="extraccion-confirmar"
                            onClick={() => setMostrarConfirmacion(true)}
                            disabled={!esquemaA || !esquemaB || !grafoA || !grafoB}
                        >
                            Confirmar extracción
                        </button>
                    </div>

                </section>
            </div>


            {mostrarConfirmacion && (
                <div className="confirmacion-fondo">
                    <div
                        className="confirmacion-modal"
                        role="dialog"
                        aria-modal="true"
                        aria-labelledby="titulo-confirmacion"
                        aria-describedby="descripcion-confirmacion"
                    >
                        <h2 id="titulo-confirmacion">
                            ¿Deseas continuar?
                        </h2>

                        <p id="descripcion-confirmacion">
                            Confirma que has revisado los elementos
                            extraídos de los esquemas A y B.
                            Al continuar, accederás a los resultados
                            de comparación.
                        </p>

                        <p className="confirmacion-nota">
                            La confirmación no garantiza que todos
                            los elementos hayan sido interpretados
                            correctamente.
                        </p>

                        <div className="confirmacion-acciones">
                            <button
                                type="button"
                                className="confirmacion-cancelar"
                                onClick={() => setMostrarConfirmacion(false)}
                            >
                                Cancelar
                            </button>

                            <button
                                type="button"
                                className="confirmacion-aceptar"
                                onClick={aceptarConfirmacion}
                            >
                                Confirmar y continuar
                            </button>
                        </div>
                    </div>
                </div>
            )}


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
