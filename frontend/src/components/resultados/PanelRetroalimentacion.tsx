import { useState } from "react";
import type { RegistroVista } from "./types";

type Props = {
    seleccionado: RegistroVista | null;
};

function NavegadorExplicaciones({ registro }: { registro: RegistroVista }) {
    const [indice, setIndice] = useState(0);
    const clasificaciones = registro.clasificaciones ?? [];
    const total = clasificaciones.length;
    const actual = clasificaciones[indice];

    if (total === 0) {
        const mensaje = registro.categoria === "Sin correspondencia"
            ? "No se consolidó una correspondencia para este elemento. Esto no demuestra que no exista un elemento equivalente en el otro esquema; si hay asociaciones candidatas, deben consultarse en Inciertas."
            : registro.categoria === "Inciertas"
                ? "Esta asociación quedó como alternativa no consolidada. No hay una explicación específica disponible con las evidencias actuales."
                : "Este resultado no tiene una clasificación específica asociada.";
        return <p className="resultados-vacio">{mensaje}</p>;
    }

    return (
        <div className="retroalimentacion-navegador">
            <div className="retroalimentacion-cabecera">
                <strong>{actual.nombre}</strong>
                <span>{actual.codigo}</span>
            </div>

            {actual.texto ? (
                <>
                    <p>{actual.texto}</p>
                    {actual.limitacion && (
                        <p className="retroalimentacion-limitacion">
                            <strong>Limitación: </strong>{actual.limitacion}
                        </p>
                    )}
                </>
            ) : (
                <p className="resultados-vacio">
                    No se dispone de una explicación generada para esta clasificación.
                </p>
            )}

            <div className="retroalimentacion-navegacion">
                <span>{indice + 1} de {total}</span>
                <div className="retroalimentacion-botones">
                    <button type="button" disabled={indice === 0}
                        onClick={() => setIndice(indice - 1)}>Anterior</button>
                    <button type="button" disabled={indice === total - 1}
                        onClick={() => setIndice(indice + 1)}>Siguiente</button>
                </div>
            </div>
        </div>
    );
}

export default function PanelRetroalimentacion({ seleccionado }: Props) {
    return (
        <section className="resultados-detalle">
            <h2>Retroalimentación explicable</h2>
            {!seleccionado ? (
                <p className="resultados-vacio">
                    Selecciona un resultado para consultar su retroalimentación.
                </p>
            ) : (
                <NavegadorExplicaciones key={seleccionado.id} registro={seleccionado} />
            )}
        </section>
    );
}
