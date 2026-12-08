export type Categoria =
    | "Correspondencias"
    | "Divergencias"
    | "Sin correspondencia"
    | "Inciertas";

export type ComponenteVista =
    | "REL"
    | "ATR"
    | "REF"
    | "FUN"
    | "OTRO";

export type RegistroVista = {
    id: string;
    categoria: Categoria;
    componente: ComponenteVista;
    elementoA: string | null;
    elementoB: string | null;
    detalle: string | null;
    estado: string | null;
    evidencia?: unknown;
    clasificaciones?: {
        codigo: string;
        nombre: string;
        texto?: string;
        limitacion?: string | null;
        identificador?: string;
    }[];
};

export const CATEGORIAS: Categoria[] = [
    "Correspondencias",
    "Divergencias",
    "Sin correspondencia",
    "Inciertas",
];

export const NOMBRES_COMPONENTES: Record<ComponenteVista, string> = {
    REL: "Relaciones",
    ATR: "Atributos",
    REF: "Referencias",
    FUN: "Dependencias funcionales",
    OTRO: "Otros",
};
