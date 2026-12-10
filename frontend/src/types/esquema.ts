/*
 * Define los tipos y estructuras de los esquemas relacionales
 * extraídos por M-02 y utilizados en el frontend.
 */

// ATRIBUTOS DE UNA RELACIÓN 
export type Atributo = {
    nombre: string;
    es_pk: boolean;
    es_fk: boolean;
    es_cursiva?: boolean;
    estado_fk?: string;
};

// RELACIONES DEL ESQUEMA
export type Relacion = {
    nombre: string;
    pagina: number;
    atributos: Atributo[];
    llave_primaria: string[];
    coordenadas?: number[] | null;
};

// DEPENDENCIAS REFERENCIALES
export type Referencia = {
    pagina: number;
    relacion_origen: string | null;
    atributo_origen: string | null;
    relacion_destino: string | null;
    atributo_destino: string | null;
    conexion_completa: boolean;
    evidencia: Record<string, unknown>;
};

// DIAGNÓSTICOS
export type Diagnostico = {
    codigo: string;
    nivel: string;
    alcance: Record<string, unknown>;
    descripcion: string;
};

// ESQUEMA EXTRAÍDO POR M-02
export type EsquemaExtraido = {
    documento: string;
    relaciones: Relacion[];
    dependencias_referenciales: Referencia[];
    referencias_incompletas: Referencia[];
    diagnosticos: Diagnostico[];
};
