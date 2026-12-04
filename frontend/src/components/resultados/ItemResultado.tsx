
import type { RegistroVista } from "./types";
import type { GrafoSerializado } from "../../types/grafo";
import {
    nombreVisible,
    obtenerDependenciasFUN,
} from "./formatoElementos";
import FichaReferencia from "./FichaReferencia";

type Props = {
    registro: RegistroVista;
    grafoA: GrafoSerializado | null;
    grafoB: GrafoSerializado | null;
    activo: boolean;
    seleccionar: () => void;
};

export default function ItemResultado({
    registro, grafoA, grafoB, activo, seleccionar
}: Props) {
    const esReferencia = registro.componente === "REF";
    const fun = registro.componente === "FUN"
        ? obtenerDependenciasFUN(registro.evidencia)
        : null;

    const nombreA = fun
        ? `${fun.a.nombre_relacion}: ${fun.a.determinante.join(", ") || "∅"} → ${fun.a.determinado.join(", ") || "∅"}`
        : nombreVisible(registro.elementoA, grafoA);

    const nombreB = fun
        ? `${fun.b.nombre_relacion}: ${fun.b.determinante.join(", ") || "∅"} → ${fun.b.determinado.join(", ") || "∅"}`
        : nombreVisible(registro.elementoB, grafoB);

    return (
        <button
            type="button"
            className={"resultados-item" + (activo ? " seleccionado" : "")}
            onClick={seleccionar}
        >
            {esReferencia ? (
                <div className="resultado-ref-contenedor">
                    <FichaReferencia titulo="ESQUEMA A" identificador={registro.elementoA} grafo={grafoA} />
                    {registro.elementoA && registro.elementoB && (
                        <span className="resultado-referencia-simbolo">↕</span>
                    )}
                    <FichaReferencia titulo="ESQUEMA B" identificador={registro.elementoB} grafo={grafoB} />
                </div>
            ) : fun ? (
                <div className="resultado-referencia">
                    <span className="resultado-referencia-linea">{nombreA}</span>
                    <span className="resultado-referencia-simbolo">↕</span>
                    <span className="resultado-referencia-linea">{nombreB}</span>
                </div>
            ) : (
                <strong>
                    {registro.elementoA !== null && registro.elementoB !== null
                        ? `${nombreA} ↔ ${nombreB}`
                        : registro.elementoA !== null
                            ? `Esquema A: ${nombreA}`
                            : `Esquema B: ${nombreB}`}
                </strong>
            )}

        </button>
    );
}
