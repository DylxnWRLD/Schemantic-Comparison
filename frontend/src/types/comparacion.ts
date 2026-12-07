/*
 * Resultados de M-04.
 *
 * Representa la salida de consolidar_hallazgos()
 * y clasificar_resultados().
 *
 * No incorpora nuevas reglas de comparación.
 */

export type Evidencias = Record<string, unknown>;

// Asociación consolidada condicionalmente.
export type CorrespondenciaConsolidada = {
    componente: string;
    elemento_a: string;
    elemento_b: string;
    nombre_a?: string | null;
    nombre_b?: string | null;
    estado: string;
    criterio: string;
    evidencias: Evidencias;

    componente_a?: string;
    componente_b?: string;
    alcance_correspondencia?: string;
    evidencias_referenciales?: unknown[];
};

// Diferencia observable registrada en D_cons.
export type DivergenciaConsolidada = {
    componente: string;
    tipo: string;
    elemento_a: string | null;
    elemento_b: string | null;
    [clave: string]: unknown;
};

// Alternativa que no quedó consolidada.
export type CorrespondenciaIncierta = {
    componente: string;
    elemento_a: string;
    elemento_b: string;
    estado: string;
    evidencias: Evidencias;
};

// Registro asociado con un código de la taxonomía.
export type HallazgoTaxonomia = {
    codigo: string;
    clasificacion: string;
    componente: string;
    elemento_a: string | null;
    elemento_b: string | null;
    estado: string;
    evidencia: Evidencias;
    limitacion_catalogo: string;
};

// Código cuya evaluación está pendiente.
export type ReglaPendiente = {
    codigo: string;
    motivo: string;
    estado: string;
};

// Información de la búsqueda de correspondencias.
export type BusquedaRelaciones = {
    estado: string;
    soluciones: Array<Record<string, string>>;
    objetivo: number[] | null;
    asignaciones_exploradas: number;
    advertencia: string;
};

// Clasificaciones obtenidas del catálogo.
export type ClasificacionesTaxonomia = {
    correspondencias: HallazgoTaxonomia[];
    divergencias: HallazgoTaxonomia[];
    sin_correspondencia: HallazgoTaxonomia[];

    diagnosticos: Array<Record<string, unknown>>;
    sin_clasificar: Array<Record<string, unknown>>;
    pendientes: ReglaPendiente[];

    fuente_taxonomia: string;
    advertencia: string;
};

// Estructura completa de R_comp.
export type ExplicacionEspecifica = {
    codigo: string;
    identificador: string;
    elemento_a: string | null;
    elemento_b: string | null;
    texto: string;
    evidencia: Evidencias;
    limitacion?: string | null;
    estado_seleccion?: string;
};

export type RetroalimentacionEspecifica = {
    explicaciones: ExplicacionEspecifica[];
    pendientes: Array<Record<string, unknown>>;
};

export type ResultadoComparacion = {
    fase: number;

    C_cons: {
        relaciones: CorrespondenciaConsolidada[];
        atributos: CorrespondenciaConsolidada[];
        referencias: CorrespondenciaConsolidada[];
    };

    D_cons: DivergenciaConsolidada[];

    SC: {
        sin_correspondencia_consolidada_a: string[];
        sin_correspondencia_consolidada_b: string[];
        nota: string;
    };

    I_comp: {
        relaciones: CorrespondenciaIncierta[];
        atributos: CorrespondenciaIncierta[];

        atributos_pendientes_en_relaciones_consolidadas:
        Array<{
            elemento_a: string;
            elemento_b: string;
        }>;

        busqueda_relaciones: BusquedaRelaciones;
    };

    E_comp: {
        candidatas_relaciones: number;
        candidatas_atributos: number;
        dependencias_fase5: Record<string, unknown>;
    };

    D_A: Array<Record<string, unknown>>;
    D_B: Array<Record<string, unknown>>;

    SimG: number | null;

    estado: string;
    advertencia: string;

    clasificaciones_taxonomia: ClasificacionesTaxonomia;

    retroalimentacion_especifica?: RetroalimentacionEspecifica;
};
