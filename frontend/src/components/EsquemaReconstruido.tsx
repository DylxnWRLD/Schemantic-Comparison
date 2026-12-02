
import { useMemo } from "react";

import {
    ReactFlow,
    Background,
    Controls,
    MarkerType,
    type Edge,
} from "@xyflow/react";


import "@xyflow/react/dist/style.css";

import RelacionNodo, {
    type AtributoVisual,
    type NodoRelacionVisual,
} from "./RelacionNodo";

import type {
    GrafoSerializado,
    NodoAtributo,
    NodoRelacion,
} from "../types/grafo";

import "../styles/EsquemaReconstruido.css";

// Registrar el componente personalizado de React Flow.
const tiposNodo = {
    relacion: RelacionNodo,
};

type EsquemaReconstruidoProps = {
    grafo: GrafoSerializado;
    elementoResaltado?: string | null;
};

function EsquemaReconstruido({
    grafo,
    elementoResaltado = null,
}: EsquemaReconstruidoProps) {

    // Preparar la representación visual a partir de M-03.
    const { nodosVisuales, aristasVisuales } = useMemo(() => {

        // Una referencia se identifica por sus extremos y su clave.
        const referenciaSeleccionada = grafo.edges.find(
            (arista) => arista.tipo === "dependencia_referencial" &&
                `${arista.source}->${arista.target}#${arista.key}` === elementoResaltado
        );

        // 1. Separar los vértices por tipo.
        const relaciones = grafo.nodes.filter(
            (nodo): nodo is NodoRelacion =>
                nodo.tipo === "relacion"
        );

        const atributos = grafo.nodes.filter(
            (nodo): nodo is NodoAtributo =>
                nodo.tipo === "atributo"
        );

        // 2. Buscar atributos por identificador.
        const atributosPorId = new Map(
            atributos.map((atributo) => [
                atributo.id,
                atributo,
            ])
        );

        // 3. Agrupar atributos mediante aristas de pertenencia.
        const atributosPorRelacion = new Map<
            string,
            AtributoVisual[]
        >();

        for (const relacion of relaciones) {
            atributosPorRelacion.set(relacion.id, []);
        }

        for (const arista of grafo.edges) {

            if (arista.tipo !== "pertenencia") {
                continue;
            }

            const atributo = atributosPorId.get(arista.target);
            const lista = atributosPorRelacion.get(arista.source);

            if (!atributo || !lista) {
                continue;
            }

            lista.push({
                id: atributo.id,
                nombre: atributo.nombre,
                es_pk: atributo.es_pk,
                es_fk: atributo.es_fk,
                es_cursiva: atributo.es_cursiva,
                resaltado: atributo.id === elementoResaltado ||
                    atributo.id === referenciaSeleccionada?.source ||
                    atributo.id === referenciaSeleccionada?.target,
            });
        }

        // 4. Calcular tamaños aproximados de las relaciones.
        const anchoPorRelacion = relaciones.map((relacion) => {
            const cantidad =
                atributosPorRelacion.get(relacion.id)?.length ?? 0;

            return Math.max(180, cantidad * 165);
        });

        // Utilizar dos columnas cuando existan varias relaciones.
        const columnas = relaciones.length > 1 ? 2 : 1;

        const anchoPrimeraColumna = Math.max(
            180,
            ...anchoPorRelacion.filter((_, indice) => indice % 2 === 0)
        );

        const separacionHorizontal = 160;
        const separacionVertical = 220;

        // 5. Crear los nodos visuales.
        const nodosVisuales: NodoRelacionVisual[] =
            relaciones.map((relacion, indice) => {

                const columna = indice % columnas;
                const fila = Math.floor(indice / columnas);

                const x =
                    columna === 0
                        ? 0
                        : anchoPrimeraColumna + separacionHorizontal;

                const y = fila * separacionVertical;

                return {
                    id: relacion.id,
                    type: "relacion",
                    position: { x, y },

                    data: {
                        nombre: relacion.nombre,
                        resaltado: relacion.id === elementoResaltado,
                        atributos:
                            atributosPorRelacion.get(relacion.id) ?? [],
                    },

                    draggable: false,
                    selectable: true,
                };
            });

        // 6. Buscar la relación propietaria de cada atributo.
        const relacionDeAtributo = new Map(
            atributos.map((atributo) => [
                atributo.id,
                atributo.relacion,
            ])
        );

        // 7. Transformar las dependencias referenciales.
        const aristasVisuales: Edge[] = [];

        for (const [indice, arista] of grafo.edges.entries()) {

            if (arista.tipo !== "dependencia_referencial") {
                continue;
            }

            const relacionOrigen =
                relacionDeAtributo.get(arista.source);

            const relacionDestino =
                relacionDeAtributo.get(arista.target);

            // Solo dibujar referencias con extremos existentes.
            if (!relacionOrigen || !relacionDestino) {
                continue;
            }

            aristasVisuales.push({
                id: `referencia-${indice}-${arista.key}`,

                source: relacionOrigen,
                target: relacionDestino,

                // Conectar los compartimentos de atributos.
                sourceHandle: `origen:${arista.source}`,
                targetHandle: `destino:${arista.target}`,

                type: "smoothstep",

                className: "arista-referencial" +
                    (arista === referenciaSeleccionada ? " arista-resaltada" : ""),
                zIndex: arista === referenciaSeleccionada ? 2 : 0,

                markerEnd: {
                    type: MarkerType.ArrowClosed,
                    color: arista === referenciaSeleccionada ? "#b45309" : "var(--color-referencia)",
                },

                selectable: false,
            });
        }

        return {
            nodosVisuales,
            aristasVisuales,
        };

    }, [grafo, elementoResaltado]);

    return (
        <div className="esquema-reconstruido">

            {nodosVisuales.length === 0 ? (

                <div className="esquema-reconstruido-vacio">
                    No se identificaron relaciones para reconstruir.
                </div>

            ) : (

                <ReactFlow
                    nodes={nodosVisuales}
                    edges={aristasVisuales}
                    nodeTypes={tiposNodo}
                    fitView
                    fitViewOptions={{ padding: 0.2 }}
                    nodesDraggable={false}
                    nodesConnectable={false}
                    edgesReconnectable={false}
                    deleteKeyCode={null}
                    minZoom={0.1}
                    maxZoom={2}
                >

                    <Background
                        color="#d9e2ed"
                        gap={20}
                    />

                    <Controls
                        showInteractive={false}
                    />

                </ReactFlow>

            )}

        </div>
    );
}

export default EsquemaReconstruido;
