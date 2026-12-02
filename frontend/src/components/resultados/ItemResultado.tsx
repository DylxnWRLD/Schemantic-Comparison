import type { RegistroVista } from "./types";
import type { GrafoSerializado } from "../../types/grafo";
import { nombreVisible, nombreReferenciaVisible, obtenerDependenciasFUN } from "./formatoElementos";

type Props = { registro: RegistroVista; grafoA: GrafoSerializado | null; grafoB: GrafoSerializado | null; activo: boolean; seleccionar: () => void };
export default function ItemResultado({ registro, grafoA, grafoB, activo, seleccionar }: Props) {
    const formato = registro.componente === "REF" ? nombreReferenciaVisible : nombreVisible;
    const fun = registro.componente === "FUN" ? obtenerDependenciasFUN(registro.evidencia) : null;
    const nombreA = fun ? `${fun.a.nombre_relacion}: ${fun.a.determinante.join(", ") || "∅"} → ${fun.a.determinado.join(", ") || "∅"}` : formato(registro.elementoA, grafoA);
    const nombreB = fun ? `${fun.b.nombre_relacion}: ${fun.b.determinante.join(", ") || "∅"} → ${fun.b.determinado.join(", ") || "∅"}` : formato(registro.elementoB, grafoB);
    return (
        <button type="button" className={"resultados-item" + (activo ? " seleccionado" : "")} onClick={seleccionar}>
            {fun || registro.componente === "REF" ? (
                <div className="resultado-referencia">
                    <span className="resultado-referencia-linea">{nombreA}</span>
                    <span className="resultado-referencia-simbolo">↕</span>
                    <span className="resultado-referencia-linea">{nombreB}</span>
                </div>
            ) : <strong>{registro.elementoA !== null && registro.elementoB !== null ? `${nombreA} ↔ ${nombreB}` : registro.elementoA !== null ? `Esquema A: ${nombreA}` : `Esquema B: ${nombreB}`}</strong>}
            {registro.detalle && <small>{registro.detalle}</small>}
            {registro.estado && <small>{registro.estado}</small>}
        </button>
    );
}
