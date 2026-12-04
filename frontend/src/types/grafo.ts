
/*
 * Representación auxiliar del grafo de M-03.
 *
 * El grafo principal sigue siendo nx.MultiDiGraph
 * en el backend Python.
 */

// Vértice que representa una relación.
export type NodoRelacion = {
    id: string;
    tipo: "relacion";
    nombre: string;
    pagina: number;
    llave_primaria: string[];
    coordenadas?: number[] | null;
};

// Vértice que representa un atributo.
export type NodoAtributo = {
    id: string;
    tipo: "atributo";
    nombre: string;
    relacion: string;
    pagina: number;
    es_pk: boolean;
    es_fk: boolean;
    es_cursiva: boolean;
    estado_fk: string;
};

// Un vértice puede ser una relación o un atributo.
export type NodoGrafo = NodoRelacion | NodoAtributo;

// Arista que une una relación con un atributo.
export type AristaPertenencia = {
    source: string;
    target: string;
    key: number | string;
    tipo: "pertenencia";
};

// Arista que representa una referencia.
export type AristaReferencia = {
    source: string;
    target: string;
    key: number | string;
    tipo: "dependencia_referencial";
    pagina: number;
    evidencia?: Record<string, unknown>;
};

// Tipos de aristas del grafo.
export type AristaGrafo =
    | AristaPertenencia
    | AristaReferencia;

// Información complementaria de M-03.
export type MetadatosGrafo = {
    documento: string;
    diagnosticos: Record<string, unknown>[];
    referencias_incompletas: Record<string, unknown>[];
    referencias_no_modeladas: Record<string, unknown>[];
    referencias_compuestas_candidatas: Record<string, unknown>[];
    dependencias_funcionales_observables: Record<string, unknown>[];
};

// Estructura generada por nx.node_link_data().
export type GrafoSerializado = {
    directed: boolean;
    multigraph: boolean;
    graph: MetadatosGrafo;
    nodes: NodoGrafo[];
    edges: AristaGrafo[];
};
