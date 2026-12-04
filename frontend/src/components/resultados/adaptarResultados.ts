
import type { ResultadoComparacion } from "../../types/comparacion";
import type { GrafoSerializado } from "../../types/grafo";
import type { ComponenteVista, RegistroVista } from "./types";

// Normaliza el nombre del componente únicamente
// para el filtrado y la presentación.
function normalizarComponente(valor: string): ComponenteVista {
    const texto = valor.trim().toUpperCase();

    if (
        texto === "REL" ||
        texto === "RELACIÓN" ||
        texto === "RELACION" ||
        texto === "RELACIONES"
    ) {
        return "REL";
    }

    if (
        texto === "ATR" ||
        texto.startsWith("ATR-") ||
        texto === "ATRIBUTO" ||
        texto === "ATRIBUTOS"
    ) {
        return "ATR";
    }

    if (
        texto === "REF" ||
        texto === "REFERENCIA" ||
        texto === "REFERENCIAS"
    ) {
        return "REF";
    }

    if (
        texto === "FUN" ||
        texto.includes("DEPENDENCIA FUNCIONAL")
    ) {
        return "FUN";
    }

    return "OTRO";
}

/*
 * Convierte los resultados estructurados de R_comp
 * al formato requerido por la interfaz.
 *
 * No crea correspondencias ni divergencias nuevas.
 * No modifica las clasificaciones originales.
 * No genera explicaciones de M-05.
 */
export function obtenerRegistros(
    comparacion: ResultadoComparacion | null
): RegistroVista[] {
    if (!comparacion) {
        return [];
    }

    const registros: RegistroVista[] = [];

    // ==========================================
    // 1. CORRESPONDENCIAS CONSOLIDADAS: C_cons
    // ==========================================

    const fuentesCorrespondencias = [
        {
            componente: "REL" as const,
            datos: comparacion.C_cons.relaciones,
        },
        {
            componente: "ATR" as const,
            datos: comparacion.C_cons.atributos,
        },
        {
            componente: "REF" as const,
            datos: comparacion.C_cons.referencias,
        },
    ];

    for (const fuente of fuentesCorrespondencias) {
        fuente.datos.forEach((correspondencia, indice) => {
            registros.push({
                id: `C-${fuente.componente}-${indice}`,
                categoria: "Correspondencias",
                componente: fuente.componente,
                elementoA: correspondencia.elemento_a ?? null,
                elementoB: correspondencia.elemento_b ?? null,
                detalle: null,
                estado: correspondencia.estado ?? null,
                evidencia: correspondencia.evidencias,
            });
        });
    }

    // ==========================================
    // 2. DIVERGENCIAS CONSOLIDADAS: D_cons
    // ==========================================

    comparacion.D_cons.forEach((divergencia, indice) => {
        registros.push({
            id: `D-${indice}`,
            categoria: "Divergencias",
            componente: normalizarComponente(
                divergencia.componente
            ),
            elementoA: divergencia.elemento_a ?? null,
            elementoB: divergencia.elemento_b ?? null,
            detalle: divergencia.tipo ?? null,
            estado: null,
            evidencia: divergencia.evidencia,
        });
    });

    // ==========================================
    // 3. SIN CORRESPONDENCIA CONSOLIDADA: SC
    // ==========================================

    comparacion.SC.sin_correspondencia_consolidada_a.forEach(
        (elemento, indice) => {
            registros.push({
                id: `SC-A-${indice}`,
                categoria: "Sin correspondencia",
                componente: "OTRO",
                elementoA: elemento,
                elementoB: null,
                detalle: null,
                estado: "Sin correspondencia consolidada",
            });
        }
    );

    comparacion.SC.sin_correspondencia_consolidada_b.forEach(
        (elemento, indice) => {
            registros.push({
                id: `SC-B-${indice}`,
                categoria: "Sin correspondencia",
                componente: "OTRO",
                elementoA: null,
                elementoB: elemento,
                detalle: null,
                estado: "Sin correspondencia consolidada",
            });
        }
    );

    // ==========================================
    // 4. ASOCIACIONES INCIERTAS: I_comp
    // ==========================================

    const fuentesInciertas = [
        {
            componente: "REL" as const,
            datos: comparacion.I_comp.relaciones,
        },
        {
            componente: "ATR" as const,
            datos: comparacion.I_comp.atributos,
        },
    ];

    for (const fuente of fuentesInciertas) {
        fuente.datos.forEach((incierta, indice) => {
            registros.push({
                id: `I-${fuente.componente}-${indice}`,
                categoria: "Inciertas",
                componente: fuente.componente,
                elementoA: incierta.elemento_a ?? null,
                elementoB: incierta.elemento_b ?? null,
                detalle: null,
                estado: incierta.estado ?? null,
                evidencia: incierta.evidencias,
            });
        });
    }

    const taxonomia = comparacion.clasificaciones_taxonomia;

    for (const registro of registros) {
        const hallazgos =
            registro.categoria === "Correspondencias"
                ? taxonomia.correspondencias
                : registro.categoria === "Divergencias"
                    ? taxonomia.divergencias
                    : registro.categoria === "Sin correspondencia"
                        ? taxonomia.sin_correspondencia
                        : [];

        registro.clasificaciones = hallazgos
            .filter(
                (hallazgo) =>
                    hallazgo.elemento_a === registro.elementoA &&
                    hallazgo.elemento_b === registro.elementoB
            )
            .map((hallazgo) => ({
                codigo: hallazgo.codigo,
                nombre: hallazgo.clasificacion,
            }));
    }


    return registros;
}

// ==========================================
// IDENTIFICACIÓN VISUAL DE COMPONENTES
// ==========================================

// Se utiliza especialmente para identificar
// relaciones y atributos provenientes de SC.
function componenteDeElemento(
    elemento: string,
    grafo: GrafoSerializado | null
): ComponenteVista {
    const nodo = grafo?.nodes.find(
        (n) => n.id === elemento
    );

    if (nodo?.tipo === "relacion") {
        return "REL";
    }

    if (nodo?.tipo === "atributo") {
        return "ATR";
    }

    return "OTRO";
}

// Determina qué componente debe mostrar el filtro.
// No modifica los datos originales de R_comp.
export function componenteVisible(
    registro: RegistroVista,
    grafoA: GrafoSerializado | null,
    grafoB: GrafoSerializado | null
): ComponenteVista {
    if (
        registro.categoria !== "Sin correspondencia" ||
        registro.componente !== "OTRO"
    ) {
        return registro.componente;
    }

    if (registro.elementoA) {
        return componenteDeElemento(
            registro.elementoA,
            grafoA
        );
    }

    if (registro.elementoB) {
        return componenteDeElemento(
            registro.elementoB,
            grafoB
        );
    }

    return registro.componente;
}
