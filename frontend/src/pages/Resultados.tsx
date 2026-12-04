
import { useMemo, useState } from "react";

import type { ResultadoComparacion } from "../types/comparacion";
import type { GrafoSerializado } from "../types/grafo";
import type { Categoria } from "../components/resultados/types";

import {
    obtenerRegistros,
    componenteVisible,
} from "../components/resultados/adaptarResultados";

import VisoresEsquemas from "../components/resultados/VisoresEsquemas";
import PestanasResultados from "../components/resultados/PestanasResultados";
import ListadoResultados from "../components/resultados/ListadoResultados";
import PanelRetroalimentacion from "../components/resultados/PanelRetroalimentacion";

import "../styles/Resultados.css";

type ResultadosProps = {
    archivoA: File | null;
    archivoB: File | null;
    comparacion: ResultadoComparacion | null;
    grafoA: GrafoSerializado | null;
    grafoB: GrafoSerializado | null;
};

export default function Resultados({
    archivoA,
    archivoB,
    comparacion,
    grafoA,
    grafoB,
}: ResultadosProps) {

    // Estado de navegación de resultados
    const [categoriaActual, setCategoriaActual] =
        useState<Categoria>("Correspondencias");

    const [componenteActual, setComponenteActual] =
        useState("REL");

    const [idSeleccionado, setIdSeleccionado] =
        useState<string | null>(null);

    // Registros obtenidos de M-04
    const registros = useMemo(
        () => obtenerRegistros(comparacion),
        [comparacion]
    );

    const registrosCategoria = registros.filter(
        (r) => r.categoria === categoriaActual
    );

    const componente = (r: typeof registros[number]) =>
        componenteVisible(r, grafoA, grafoB);

    const componentesDisponibles = Array.from(
        new Set(registrosCategoria.map(componente))
    );

    const filtro =
        componenteActual === "Todos" ||
            componentesDisponibles.some(
                (c) => c === componenteActual
            )
            ? componenteActual
            : "Todos";

    const registrosFiltrados = registrosCategoria.filter(
        (r) =>
            filtro === "Todos" ||
            componente(r) === filtro
    );

    const seleccionado =
        registrosFiltrados.find(
            (r) => r.id === idSeleccionado
        ) ?? null;

    function cambiarCategoria(categoria: Categoria) {
        setCategoriaActual(categoria);
        setComponenteActual(
            categoria === "Correspondencias" ? "REL" : "Todos"
        );
        setIdSeleccionado(null);
    }

    function cambiarComponente(valor: string) {
        setComponenteActual(valor);
        setIdSeleccionado(null);
    }

    return (
        <div className="pantalla-resultados">

            <div className="resultados-distribucion">

                {/* COLUMNA IZQUIERDA: PESTAÑAS Y LISTADO */}
                <section
                    className={`resultados-zona-listado ${categoriaActual === "Correspondencias"
                        ? "resultados-categoria-correspondencias"
                        : categoriaActual === "Divergencias"
                            ? "resultados-categoria-divergencias"
                            : ""
                        }`}
                >

                    <PestanasResultados
                        registros={registros}
                        categoriaActual={categoriaActual}
                        cambiarCategoria={cambiarCategoria}
                    />

                    {comparacion ? (
                        <ListadoResultados
                            categoriaActual={categoriaActual}
                            componenteActual={filtro}
                            cambiarComponente={cambiarComponente}
                            componentesDisponibles={componentesDisponibles}
                            registrosFiltrados={registrosFiltrados}
                            total={registrosCategoria.length}
                            seleccionado={seleccionado}
                            seleccionar={setIdSeleccionado}
                            grafoA={grafoA}
                            grafoB={grafoB}
                        />
                    ) : (
                        <div className="resultados-sin-datos">
                            Los resultados de M-04 todavía no están disponibles.
                        </div>
                    )}
                </section>

                {/* COLUMNA DERECHA: ESQUEMAS A Y B */}
                <section className="resultados-zona-visores">
                    <VisoresEsquemas
                        archivoA={archivoA}
                        archivoB={archivoB}
                        grafoA={grafoA}
                        grafoB={grafoB}
                        seleccionado={seleccionado}
                    />
                </section>

                {/* FRANJA INFERIOR: RETROALIMENTACIÓN */}
                <section className="resultados-zona-explicacion">
                    <PanelRetroalimentacion
                        seleccionado={seleccionado}
                    />
                </section>

            </div>

        </div>
    );
}
