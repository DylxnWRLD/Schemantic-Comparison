
import {
    Handle,
    Position,
    type Node,
    type NodeProps,
} from "@xyflow/react";

import "../styles/RelacionNodo.css";

// Información de cada atributo.
export type AtributoVisual = {
    id: string;
    nombre: string;
    es_pk: boolean;
    es_fk: boolean;
    es_cursiva: boolean;
    resaltado?: boolean;
};

// Datos que recibe el componente.
export type DatosRelacionVisual = {
    [key: string]: unknown;
    nombre: string;
    atributos: AtributoVisual[];
    resaltado?: boolean;
};

// Tipo del nodo personalizado de React Flow.
export type NodoRelacionVisual = Node<
    DatosRelacionVisual,
    "relacion"
>;

function RelacionNodo({
    data,
}: NodeProps<NodoRelacionVisual>) {

    return (
        <div className={"relacion-nodo" + (data.resaltado ? " relacion-resaltada" : "")}>

            {/* NOMBRE DE LA RELACIÓN */}
            <div className="relacion-nodo-nombre">
                {data.nombre}
            </div>

            {/* ATRIBUTOS EN COMPARTIMENTOS HORIZONTALES */}
            <div className="relacion-nodo-atributos">

                {data.atributos.map((atributo) => (
                    <div
                        className={"relacion-nodo-atributo" + (atributo.resaltado ? " atributo-resaltado" : "")}
                        key={atributo.id}
                    >

                        {/* Punto de llegada de una referencia */}
                        <Handle
                            type="target"
                            position={Position.Bottom}
                            id={`destino:${atributo.id}`}
                            className="relacion-nodo-conector"
                            isConnectable={false}
                        />

                        <span
                            className={
                                "relacion-nodo-texto" +
                                (atributo.es_pk ? " es-pk" : "") +
                                (atributo.es_cursiva ? " es-cursiva" : "")
                            }
                            title={
                                atributo.nombre +
                                (atributo.es_pk ? " · Llave primaria" : "") +
                                (atributo.es_fk ? " · Llave foránea confirmada" : "")
                            }
                        >
                            {atributo.nombre}
                        </span>

                        {/* Punto de salida de una referencia */}
                        <Handle
                            type="source"
                            position={Position.Top}
                            id={`origen:${atributo.id}`}
                            className="relacion-nodo-conector"
                            isConnectable={false}
                        />


                    </div>
                ))}

            </div>
        </div>
    );
}

export default RelacionNodo;
