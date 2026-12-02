
import { useEffect, useState } from "react";
import VisorPDF from "../components/VisorPDF";
import "../styles/Resultados.css";

// Las cuatro categorías visibles de resultados.
export type CategoriaResultado =
    | "Correspondencias"
    | "Divergencias"
    | "Sin correspondencia"
    | "Inciertas";

// Componentes definidos para la clasificación.
export type ComponenteResultado =
    | "REL"
    | "ATR-PK"
    | "ATR-FK"
    | "ATR-NL"
    | "REF"
    | "FUN";

// Modelo de presentación, no salida definitiva de M-04.
export type HallazgoVista = {
    id: string;
    categoria: CategoriaResultado;
    componente: ComponenteResultado;
    codigo: string;
    titulo: string;
    descripcion: string;
    elementosA: string[];
    elementosB: string[];
};

type ResultadosProps = {
    archivoA: File | null;
    archivoB: File | null;
    hallazgos?: HallazgoVista[];
};

const CATEGORIAS: CategoriaResultado[] = [
    "Correspondencias",
    "Divergencias",
    "Sin correspondencia",
    "Inciertas",
];

const COMPONENTES: ComponenteResultado[] = [
    "REL",
    "ATR-PK",
    "ATR-FK",
    "ATR-NL",
    "REF",
    "FUN",
];

function Resultados({
    archivoA,
    archivoB,
    hallazgos = [],
}: ResultadosProps) {
    // Estado de la interfaz.
    const [categoriaActual, setCategoriaActual] =
        useState<CategoriaResultado>("Correspondencias");

    const [filtroComponente, setFiltroComponente] =
        useState<"Todos" | ComponenteResultado>("Todos");

    const [hallazgoSeleccionado, setHallazgoSeleccionado] =
        useState<string | null>(null);

    const [visorAbierto, setVisorAbierto] =
        useState<"A" | "B" | null>(null);

    // Direcciones temporales de los PDF.
    const [urlA, setUrlA] = useState<string | null>(null);
    const [urlB, setUrlB] = useState<string | null>(null);

    useEffect(() => {
        if (!archivoA) {
            setUrlA(null);
            return;
        }

        const url = URL.createObjectURL(archivoA);
        setUrlA(url);

        return () => URL.revokeObjectURL(url);
    }, [archivoA]);

    useEffect(() => {
        if (!archivoB) {
            setUrlB(null);
            return;
        }

        const url = URL.createObjectURL(archivoB);
        setUrlB(url);

        return () => URL.revokeObjectURL(url);
    }, [archivoB]);

    // Filtrar los hallazgos sin modificar los datos originales.
    const hallazgosFiltrados = hallazgos.filter((hallazgo) => {
        const coincideCategoria =
            hallazgo.categoria === categoriaActual;

        const coincideComponente =
            filtroComponente === "Todos" ||
            hallazgo.componente === filtroComponente;

        return coincideCategoria && coincideComponente;
    });

    // Buscar la información del hallazgo seleccionado.
    const seleccionado =
        hallazgosFiltrados.find(
            (hallazgo) => hallazgo.id === hallazgoSeleccionado
        ) ?? null;

    function cambiarCategoria(categoria: CategoriaResultado) {
        setCategoriaActual(categoria);
        setFiltroComponente("Todos");
        setHallazgoSeleccionado(null);
    }

    return (
        <div className="pantalla-resultados">
            <div className="resultados-contenedor">

                {/* DOCUMENTOS ORIGINALES */}
                <section className="resultados-documentos">
                    <div className="resultados-documento">
                        <div className="resultados-documento-cabecera">
                            <h2>Esquema relacional A</h2>

                            <button
                                type="button"
                                onClick={() => setVisorAbierto("A")}
                                disabled={!urlA}
                            >
                                ⛶ Ampliar
                            </button>
                        </div>

                        <div className="resultados-documento-marco">
                            {urlA ? (
                                <iframe
                                    src={urlA}
                                    title="Vista del esquema A"
                                />
                            ) : (
                                <p>No hay un PDF del esquema A.</p>
                            )}
                        </div>

                        <p className="resultados-nombre">
                            {archivoA?.name ?? "Sin archivo"}
                        </p>
                    </div>

                    <div className="resultados-documento">
                        <div className="resultados-documento-cabecera">
                            <h2>Esquema relacional B</h2>

                            <button
                                type="button"
                                onClick={() => setVisorAbierto("B")}
                                disabled={!urlB}
                            >
                                ⛶ Ampliar
                            </button>
                        </div>

                        <div className="resultados-documento-marco">
                            {urlB ? (
                                <iframe
                                    src={urlB}
                                    title="Vista del esquema B"
                                />
                            ) : (
                                <p>No hay un PDF del esquema B.</p>
                            )}
                        </div>

                        <p className="resultados-nombre">
                            {archivoB?.name ?? "Sin archivo"}
                        </p>
                    </div>
                </section>

                {/* PESTAÑAS */}
                <nav
                    className="resultados-pestanas"
                    aria-label="Categorías de resultados"
                >
                    {CATEGORIAS.map((categoria) => (
                        <button
                            key={categoria}
                            type="button"
                            className={
                                categoriaActual === categoria ? "activa" : ""
                            }
                            onClick={() => cambiarCategoria(categoria)}
                            aria-current={
                                categoriaActual === categoria ? "true" : undefined
                            }
                        >
                            {categoria}
                        </button>
                    ))}
                </nav>

                {/* LISTA Y EXPLICACIÓN */}
                <section className="resultados-zona-inferior">

                    <div className="resultados-lista">
                        <h2>{categoriaActual}</h2>

                        <div className="resultados-filtro">
                            <label htmlFor="filtro-componente">
                                Filtrar por componente:
                            </label>

                            <select
                                id="filtro-componente"
                                value={filtroComponente}
                                onChange={(evento) => {
                                    setFiltroComponente(
                                        evento.target.value as
                                        | "Todos"
                                        | ComponenteResultado
                                    );

                                    setHallazgoSeleccionado(null);
                                }}
                            >
                                <option value="Todos">Todos</option>

                                {COMPONENTES.map((componente) => (
                                    <option
                                        key={componente}
                                        value={componente}
                                    >
                                        {componente}
                                    </option>
                                ))}
                            </select>
                        </div>

                        <p className="resultados-total">
                            Hallazgos mostrados: {hallazgosFiltrados.length}
                        </p>

                        <div className="resultados-listado">
                            {hallazgosFiltrados.length === 0 ? (
                                <div className="resultados-vacio">
                                    {hallazgos.length === 0 ? (
                                        <>
                                            <strong>Comparación pendiente</strong>
                                            <p>
                                                Los hallazgos aparecerán cuando
                                                se conecte M-04 con esta pantalla.
                                            </p>
                                        </>
                                    ) : (
                                        <p>
                                            No hay hallazgos para los filtros
                                            seleccionados.
                                        </p>
                                    )}
                                </div>
                            ) : (
                                hallazgosFiltrados.map((hallazgo) => (
                                    <button
                                        type="button"
                                        key={hallazgo.id}
                                        className={
                                            "resultados-hallazgo" +
                                            (hallazgo.id === hallazgoSeleccionado
                                                ? " seleccionado"
                                                : "")
                                        }
                                        onClick={() =>
                                            setHallazgoSeleccionado(hallazgo.id)
                                        }
                                        aria-pressed={
                                            hallazgo.id === hallazgoSeleccionado
                                        }
                                    >
                                        <span className="resultados-hallazgo-codigo">
                                            {hallazgo.codigo} · {hallazgo.componente}
                                        </span>

                                        <strong>{hallazgo.titulo}</strong>
                                    </button>
                                ))
                            )}
                        </div>
                    </div>

                    <div className="resultados-explicacion">
                        <h2>Explicación del hallazgo</h2>

                        {seleccionado ? (
                            <div className="resultados-explicacion-contenido">
                                <p className="resultados-explicacion-codigo">
                                    {seleccionado.codigo} · {seleccionado.componente}
                                </p>

                                <h3>{seleccionado.titulo}</h3>
                                <p>{seleccionado.descripcion}</p>

                                <div className="resultados-elementos">
                                    <div>
                                        <strong>Esquema A</strong>
                                        {seleccionado.elementosA.length > 0 ? (
                                            <ul>
                                                {seleccionado.elementosA.map(
                                                    (elemento, indice) => (
                                                        <li key={indice}>{elemento}</li>
                                                    )
                                                )}
                                            </ul>
                                        ) : (
                                            <p>Sin elemento asociado.</p>
                                        )}
                                    </div>

                                    <div>
                                        <strong>Esquema B</strong>
                                        {seleccionado.elementosB.length > 0 ? (
                                            <ul>
                                                {seleccionado.elementosB.map(
                                                    (elemento, indice) => (
                                                        <li key={indice}>{elemento}</li>
                                                    )
                                                )}
                                            </ul>
                                        ) : (
                                            <p>Sin elemento asociado.</p>
                                        )}
                                    </div>
                                </div>
                            </div>
                        ) : (
                            <div className="resultados-explicacion-vacia">
                                Selecciona un hallazgo de la lista para
                                consultar su explicación.
                            </div>
                        )}
                    </div>
                </section>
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

export default Resultados;
