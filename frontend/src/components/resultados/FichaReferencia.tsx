
import type { GrafoSerializado } from "../../types/grafo";
import {
    nombreReferenciaVisible,
    obtenerDetalleReferencia,
} from "./formatoElementos";

type Props = {
    identificador: string | null;
    grafo: GrafoSerializado | null;
    titulo: string;
};

export default function FichaReferencia({
    identificador,
    grafo,
    titulo,
}: Props) {
    if (!identificador) return null;

    const detalle = obtenerDetalleReferencia(identificador, grafo);

    return (
        <div className="resultado-ref-ficha">
            <span className="resultado-ref-esquema">{titulo}</span>

            <strong className="resultado-ref-resumen">
                {nombreReferenciaVisible(identificador, grafo)}
            </strong>

            {detalle && (
                <div className="resultado-ref-detalles">
                    <div>
                        <strong>Relación origen:</strong> {detalle.relacionOrigen}
                    </div>
                    <div>
                        <strong>Atributo origen:</strong> {detalle.atributoOrigen}
                    </div>
                    <div>
                        <strong>Relación destino:</strong> {detalle.relacionDestino}
                    </div>
                    <div>
                        <strong>Atributo destino:</strong> {detalle.atributoDestino}
                    </div>
                </div>
            )}
        </div>
    );
}
