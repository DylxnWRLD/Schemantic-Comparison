
import { useState } from "react";
import type { RegistroVista } from "./types";

type Props = {
    seleccionado: RegistroVista | null;
};

function NavegadorExplicaciones({
    registro,
}: {
    registro: RegistroVista;
}) {
    const [indice, setIndice] = useState(0);
    const clasificaciones = registro.clasificaciones ?? [];
    const total = clasificaciones.length;
    const actual = clasificaciones[indice];

    if (total === 0) {
        return (
            <p className="resultados-vacio">
                Este resultado no tiene una clasificación
                específica asociada.
            </p>
        );
    }

    return (
        <div className="retroalimentacion-navegador">
            <div className="retroalimentacion-cabecera">
                <strong>{actual.nombre}</strong>
                <span>{actual.codigo}</span>
            </div>

            <p className="resultados-vacio">
                La explicación de esta clasificación
                todavía no está disponible. Será generada
                por M-05 mediante su plantilla condicional.
            </p>

            <div className="retroalimentacion-navegacion">
                <span>
                    {indice + 1} de {total}
                </span>

                <div className="retroalimentacion-botones">
                    <button
                        type="button"
                        disabled={indice === 0}
                        onClick={() => setIndice(indice - 1)}
                    >
                        Anterior
                    </button>

                    <button
                        type="button"
                        disabled={indice === total - 1}
                        onClick={() => setIndice(indice + 1)}
                    >
                        Siguiente
                    </button>
                </div>
            </div>
        </div>
    );
}

export default function PanelRetroalimentacion({
    seleccionado,
}: Props) {
    return (
        <section className="resultados-detalle">
            <h2>Retroalimentación explicable</h2>

            {!seleccionado ? (
                <p className="resultados-vacio">
                    Selecciona un resultado para consultar
                    su retroalimentación.
                </p>
            ) : (
                <NavegadorExplicaciones
                    key={seleccionado.id}
                    registro={seleccionado}
                />
            )}
        </section>
    );
}
