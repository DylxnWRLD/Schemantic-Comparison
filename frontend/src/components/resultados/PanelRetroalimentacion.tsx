import type { RegistroVista } from "./types";
export default function PanelRetroalimentacion({ seleccionado }: { seleccionado: RegistroVista | null }) {
    return (
        <div className="resultados-detalle">
            <h2>Retroalimentación explicable</h2>

            {!seleccionado ? (
                <p className="resultados-vacio">
                    Selecciona un resultado para consultar
                    su retroalimentación cuando esté disponible.
                </p>
            ) : (
                <p className="resultados-vacio">
                    La retroalimentación de este resultado
                    todavía no está disponible.
                    Será generada por M-05 mediante las
                    plantillas condicionales correspondientes.
                </p>
            )}
        </div>
    );
}
