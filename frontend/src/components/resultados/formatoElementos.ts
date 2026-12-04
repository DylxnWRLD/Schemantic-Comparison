import type { GrafoSerializado } from "../../types/grafo";

// Solo mejora la lectura de los identificadores.
// Los identificadores originales no se modifican.
export function nombreVisible(
    valor: string | null,
    grafo: GrafoSerializado | null
): string {
    if (valor === null || valor === "") {
        return "—";
    }

    const nodo = grafo?.nodes.find((n) => n.id === valor);

    if (nodo && "nombre" in nodo && typeof nodo.nombre === "string") {
        if (
            nodo.tipo === "atributo" &&
            "relacion" in nodo &&
            typeof nodo.relacion === "string"
        ) {
            const relacion = grafo?.nodes.find(
                (n) => n.id === nodo.relacion
            );

            const nombreRelacion =
                relacion &&
                    "nombre" in relacion &&
                    typeof relacion.nombre === "string"
                    ? relacion.nombre
                    : nodo.relacion;

            return `${nombreRelacion}.${nodo.nombre}`;
        }

        return nodo.nombre;
    }

    return valor;
}

export function nombreReferenciaVisible(
    identificador: string | null,
    grafo: GrafoSerializado | null
): string {
    if (!identificador) {
        return "—";
    }

    // Buscar una arista referencial mediante su identificador.
    const arista = grafo?.edges.find(
        (arista) =>
            arista.tipo === "dependencia_referencial" &&
            `${arista.source}->${arista.target}#${arista.key}` ===
            identificador
    );

    // Utilizar los extremos de la arista cuando exista.
    if (arista) {
        const origen = nombreVisible(arista.source, grafo);
        const destino = nombreVisible(arista.target, grafo);

        return `${origen} → ${destino}`;
    }

    // Alternativa de presentación para identificadores
    // de referencias serializados como origen->destino#clave.
    const separador = identificador.indexOf("->");

    if (separador === -1) {
        return identificador;
    }

    const origenId = identificador.slice(0, separador);

    const resto = identificador.slice(separador + 2);
    const separadorClave = resto.lastIndexOf("#");

    const destinoId =
        separadorClave === -1
            ? resto
            : resto.slice(0, separadorClave);

    const origen = nombreVisible(origenId, grafo);
    const destino = nombreVisible(destinoId, grafo);

    return `${origen} → ${destino}`;
}


type DependenciaFuncionalVista = {
    nombre_relacion: string;
    determinante: string[];
    determinado: string[];
};

export function esObjeto(
    valor: unknown
): valor is Record<string, unknown> {
    return (
        typeof valor === "object" &&
        valor !== null &&
        !Array.isArray(valor)
    );
}

function esDependenciaFuncional(
    valor: unknown
): valor is DependenciaFuncionalVista {
    return (
        esObjeto(valor) &&
        typeof valor.nombre_relacion === "string" &&
        Array.isArray(valor.determinante) &&
        valor.determinante.every(
            (atributo) => typeof atributo === "string"
        ) &&
        Array.isArray(valor.determinado) &&
        valor.determinado.every(
            (atributo) => typeof atributo === "string"
        )
    );
}

export function obtenerDependenciasFUN(evidencia: unknown): {
    a: DependenciaFuncionalVista;
    b: DependenciaFuncionalVista;
} | null {
    if (!esObjeto(evidencia)) {
        return null;
    }

    const dependenciaA = evidencia.dependencia_a;
    const dependenciaB = evidencia.dependencia_b;

    if (
        !esDependenciaFuncional(dependenciaA) ||
        !esDependenciaFuncional(dependenciaB)
    ) {
        return null;
    }

    return {
        a: dependenciaA,
        b: dependenciaB,
    };
}


export type DetalleReferencia = {
    resumen: string;
    relacionOrigen: string;
    atributoOrigen: string;
    relacionDestino: string;
    atributoDestino: string;
};

export function obtenerDetalleReferencia(
    identificador: string | null,
    grafo: GrafoSerializado | null
): DetalleReferencia | null {
    if (!identificador || !grafo) return null;
    const grafoValido = grafo;

    const arista = grafo.edges.find(
        (arista) =>
            arista.tipo === "dependencia_referencial" &&
            `${arista.source}->${arista.target}#${arista.key}` === identificador
    );

    if (!arista) return null;

    function obtenerExtremo(id: string) {
        const nodo = grafoValido.nodes.find((n) => n.id === id);

        if (
            !nodo ||
            nodo.tipo !== "atributo" ||
            typeof nodo.nombre !== "string" ||
            typeof nodo.relacion !== "string"
        ) {
            return null;
        }

        const relacion = grafoValido.nodes.find(
            (n) => n.id === nodo.relacion
        );

        return {
            relacion:
                relacion && typeof relacion.nombre === "string"
                    ? relacion.nombre
                    : nodo.relacion,
            atributo: nodo.nombre,
        };
    }

    const origen = obtenerExtremo(arista.source);
    const destino = obtenerExtremo(arista.target);

    if (!origen || !destino) return null;

    return {
        resumen: nombreReferenciaVisible(identificador, grafo),
        relacionOrigen: origen.relacion,
        atributoOrigen: origen.atributo,
        relacionDestino: destino.relacion,
        atributoDestino: destino.atributo,
    };
}
