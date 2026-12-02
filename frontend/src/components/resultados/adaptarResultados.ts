import type { ResultadoComparacion } from "../../types/comparacion";
import type { GrafoSerializado } from "../../types/grafo";
import type { ComponenteVista, RegistroVista } from "./types";
import { esObjeto, obtenerDependenciasFUN } from "./formatoElementos";

// Identifica el componente para aplicar filtros visuales.
// No realiza clasificación semántica.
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
        texto.includes("DEPENDENCIA FUNCIONAL") ||
        texto.includes("DEPENDENCIAS FUNCIONALES")
    ) {
        return "FUN";
    }

    return "OTRO";
}
// Transforma R_comp en registros visuales.
// No selecciona nuevas correspondencias.
export function obtenerRegistros(
    comparacion: ResultadoComparacion | null
): RegistroVista[] {
    if (!comparacion) {
        return [];
    }

    const registros: RegistroVista[] = [];

    // 1 y 2. Hallazgos clasificados por M-04.
    const taxonomia = comparacion.clasificaciones_taxonomia;
    const fuentesClasificadas = [
        { categoria: "Correspondencias" as const, datos: taxonomia.correspondencias },
        { categoria: "Divergencias" as const, datos: taxonomia.divergencias },
        { categoria: "Sin correspondencia" as const, datos: taxonomia.sin_correspondencia },
    ];

    for (const fuente of fuentesClasificadas) {
        fuente.datos.forEach((hallazgo, indice) => {
            let evidencia: unknown = hallazgo.evidencia;

            // Recuperar evidencia funcional original si la clasificación
            // no contiene directamente las dos dependencias.
            if (normalizarComponente(hallazgo.componente) === "FUN" &&
                !obtenerDependenciasFUN(evidencia)) {
                const fase5 = comparacion.E_comp.dependencias_fase5;
                const funcionales = fase5.funcionales;
                if (esObjeto(funcionales) && Array.isArray(funcionales.parejas_evaluadas)) {
                    const pareja = funcionales.parejas_evaluadas.find(
                        (valor: unknown) => esObjeto(valor) &&
                            valor.relacion_a === hallazgo.elemento_a &&
                            valor.relacion_b === hallazgo.elemento_b &&
                            valor.estado === "evidencia_funcional_comparada"
                    );
                    if (obtenerDependenciasFUN(pareja)) evidencia = pareja;
                }
            }

            registros.push({
                id: `T-${fuente.categoria}-${hallazgo.codigo}-${indice}`,
                categoria: fuente.categoria,
                componente: normalizarComponente(hallazgo.componente),
                elementoA: hallazgo.elemento_a ?? null,
                elementoB: hallazgo.elemento_b ?? null,
                detalle: hallazgo.codigo,
                estado: hallazgo.estado ?? null,
                evidencia,
            });
        });
    }

    // 3. Sin correspondencia consolidada: SC
    // Mantener separados los elementos de A y B.

    comparacion.SC.sin_correspondencia_consolidada_a.forEach(
        (elemento, indice) => {
            if (taxonomia.sin_correspondencia.some((h) => h.elemento_a === elemento)) return;
            registros.push({
                id: `SC-A-${indice}`,
                categoria: "Sin correspondencia",
                componente: "OTRO",
                elementoA: elemento,
                elementoB: null,
                detalle: null,
                estado: "Sin correspondencia consolidada (sin clasificación)",
            });
        }
    );

    comparacion.SC.sin_correspondencia_consolidada_b.forEach(
        (elemento, indice) => {
            if (taxonomia.sin_correspondencia.some((h) => h.elemento_b === elemento)) return;
            registros.push({
                id: `SC-B-${indice}`,
                categoria: "Sin correspondencia",
                componente: "OTRO",
                elementoA: null,
                elementoB: elemento,
                detalle: null,
                estado: "Sin correspondencia consolidada (sin clasificación)",
            });
        }
    );

    // 4. Correspondencias candidatas inciertas: I_comp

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
            });
        });
    }

    return registros;
}

// Identifica el tipo de nodo dentro de los grafos
// para filtrar los elementos de SC.
function componenteDeElemento(
    elemento: string,
    grafo: GrafoSerializado | null
): ComponenteVista {
    const nodo = grafo?.nodes.find((n) => n.id === elemento);

    if (nodo?.tipo === "relacion") {
        return "REL";
    }

    if (nodo?.tipo === "atributo") {
        return "ATR";
    }

    return "OTRO";
}

export function componenteVisible(registro: RegistroVista, grafoA: GrafoSerializado | null, grafoB: GrafoSerializado | null): ComponenteVista {
    if (registro.categoria !== "Sin correspondencia" || registro.componente !== "OTRO") return registro.componente;
    if (registro.elementoA) return componenteDeElemento(registro.elementoA, grafoA);
    if (registro.elementoB) return componenteDeElemento(registro.elementoB, grafoB);
    return registro.componente;
}
