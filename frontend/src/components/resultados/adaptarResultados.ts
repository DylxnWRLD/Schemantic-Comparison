
import type { ResultadoComparacion } from "../../types/comparacion";
import type { GrafoSerializado } from "../../types/grafo";
import type { ComponenteVista, RegistroVista } from "./types";
import { esObjeto } from "./formatoElementos";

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
    const explicaciones = comparacion.retroalimentacion_especifica?.explicaciones ?? [];

    // Correspondencias de dependencias funcionales observables.
    const funcionales =
        comparacion.E_comp.dependencias_fase5.funcionales;

    const paresFun =
        esObjeto(funcionales) &&
        Array.isArray(funcionales.parejas_evaluadas)
            ? funcionales.parejas_evaluadas
            : [];

    taxonomia.correspondencias
        .filter((h) => h.codigo === "CORR-08")
        .forEach((h, indice) => {
            const par = paresFun.find((p: unknown) =>
                esObjeto(p) &&
                p.relacion_a === h.elemento_a &&
                p.relacion_b === h.elemento_b
            );

            registros.push({
                id: `C-FUN-${indice}`,
                categoria: "Correspondencias",
                componente: "FUN",
                elementoA: h.elemento_a ?? null,
                elementoB: h.elemento_b ?? null,
                detalle: null,
                estado: h.estado ?? null,
                evidencia: par ?? h.evidencia,
            });
        });

    for (const registro of registros) {
        // SC: la taxonomía original conserva elemento_a incluso para el
        // esquema B; evidencia.esquema determina el lado correcto.
        if (registro.categoria === "Sin correspondencia") {

            const lado = registro.elementoA !== null ? "A" : "B";
            const elemento = registro.elementoA ?? registro.elementoB;

            // Recuperar las clasificaciones específicas de M-04.
            const hallazgos = taxonomia.sin_correspondencia.filter(
                (h) =>
                    h.elemento_a === elemento &&
                    h.evidencia?.esquema === lado
            );

            // Asociar las explicaciones específicas de M-05.
            registro.clasificaciones = hallazgos.map((hallazgo) => {

                const explicacion = explicaciones.find(
                    (e) =>
                        e.codigo === hallazgo.codigo &&
                        e.elemento_a === registro.elementoA &&
                        e.elemento_b === registro.elementoB
                );

                return {
                    codigo: hallazgo.codigo,
                    nombre: hallazgo.clasificacion,
                    texto: explicacion?.texto,
                    limitacion: explicacion?.limitacion,
                    identificador: explicacion?.identificador,
                };
            });

            // Si no existe una clasificación específica,
            // recuperar la retroalimentación general GEN-03.
            if (registro.clasificaciones.length === 0) {

                const explicacionGeneral = explicaciones.find(
                    (e) =>
                        e.codigo === "GEN-03" &&
                        e.elemento_a === registro.elementoA &&
                        e.elemento_b === registro.elementoB
                );

                if (explicacionGeneral) {

                    registro.clasificaciones.push({
                        codigo: "GEN-03",
                        nombre: "Elemento sin correspondencia consolidada",
                        texto: explicacionGeneral.texto,
                        limitacion: explicacionGeneral.limitacion,
                        identificador: explicacionGeneral.identificador,
                    });
                }
            }

            continue;
        }

        // Las inciertas no pertenecen a la taxonomía CORR/DIV.
        // GEN-01 es una plantilla general, no una clasificación de M-04.
        if (registro.categoria === "Inciertas") {
            const explicacion = explicaciones.find((e) =>
                e.codigo === "GEN-01" &&
                e.elemento_a === registro.elementoA &&
                e.elemento_b === registro.elementoB
            );
            registro.clasificaciones = explicacion ? [{
                codigo: "GEN-01",
                nombre: "Asociación incierta (no consolidada)",
                texto: explicacion.texto,
                limitacion: explicacion.limitacion,
                identificador: explicacion.identificador,
            }] : [];
            continue;
        }

        const hallazgos = registro.categoria === "Correspondencias"
            ? taxonomia.correspondencias
            : taxonomia.divergencias;

        registro.clasificaciones = hallazgos
            .filter((hallazgo) =>
                hallazgo.elemento_a === registro.elementoA &&
                hallazgo.elemento_b === registro.elementoB &&
                (registro.componente === "FUN") ===
                    ["CORR-08", "DIV-14", "DIV-15"]
                        .includes(hallazgo.codigo)
            )
            .map((hallazgo) => {
                const explicacion = explicaciones.find((e) =>
                    e.codigo === hallazgo.codigo &&
                    e.elemento_a === hallazgo.elemento_a &&
                    e.elemento_b === hallazgo.elemento_b
                );
                return {
                    codigo: hallazgo.codigo,
                    nombre: hallazgo.clasificacion,
                    texto: explicacion?.texto,
                    limitacion: explicacion?.limitacion,
                    identificador: explicacion?.identificador,
                };
            });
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
