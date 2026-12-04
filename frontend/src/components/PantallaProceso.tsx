import "../styles/PantallaProceso.css";

export type EstadoPaso = "completado" | "actual" | "pendiente";

export type PasoProceso = {
    texto: string;
    estado: EstadoPaso;
};

type PantallaProcesoProps = {
    titulo: string;
    subtitulo: string;
    pasos: PasoProceso[];
    onCancelar?: () => void;
};

function PantallaProceso({
    titulo,
    subtitulo,
    pasos,
    onCancelar,
}: PantallaProcesoProps) {
    return (
        <div className="pantalla-proceso">
            <div className="pantalla-proceso-contenido">
                <h1 className="pantalla-proceso-titulo">
                    {titulo}
                </h1>

                <p className="pantalla-proceso-subtitulo">
                    {subtitulo}
                </p>

                <div className="pantalla-proceso-spinner" aria-hidden="true">
                    <span></span>
                    <span></span>
                    <span></span>
                    <span></span>
                    <span></span>
                    <span></span>
                    <span></span>
                    <span></span>
                </div>

                <ul className="pantalla-proceso-lista">
                    {pasos.map((paso, indice) => (
                        <li
                            key={`${paso.texto}-${indice}`}
                            className={`pantalla-proceso-item ${paso.estado}`}
                        >
                            <span className="pantalla-proceso-icono">
                                {paso.estado === "completado" && "✔"}
                                {paso.estado === "actual" && "◌"}
                                {paso.estado === "pendiente" && "○"}
                            </span>

                            <span className="pantalla-proceso-texto">
                                {paso.texto}
                            </span>
                        </li>
                    ))}
                </ul>
            </div>

            <div className="pantalla-proceso-footer">
                <button
                    type="button"
                    className="pantalla-proceso-cancelar"
                    onClick={onCancelar}
                >
                    Cancelar
                </button>
            </div>
        </div>
    );
}

export default PantallaProceso;