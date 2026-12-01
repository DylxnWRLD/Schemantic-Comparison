
import { useEffect, useRef } from "react";
import "../styles/VisorPDF.css";

type VisorPDFProps = {
    url: string;
    nombre: string;
    cerrar: () => void;
};

function VisorPDF({ url, nombre, cerrar }: VisorPDFProps) {
    const botonCerrar = useRef<HTMLButtonElement>(null);

    useEffect(() => {
        const focoAnterior = document.activeElement as HTMLElement | null;

        // Cerrar el visor presionando Escape
        function manejarTecla(evento: KeyboardEvent) {
            if (evento.key === "Escape") {
                cerrar();
            }
        }

        document.addEventListener("keydown", manejarTecla);
        botonCerrar.current?.focus();

        return () => {
            document.removeEventListener("keydown", manejarTecla);
            focoAnterior?.focus();
        };
    }, [cerrar]);

    return (
        <div
            className="visor-pdf-fondo"
            onMouseDown={(evento) => {
                if (evento.target === evento.currentTarget) {
                    cerrar();
                }
            }}
        >
            <section
                className="visor-pdf-ventana"
                role="dialog"
                aria-modal="true"
                aria-label={`Vista ampliada de ${nombre}`}
            >
                <header className="visor-pdf-encabezado">
                    <h2>{nombre}</h2>

                    <button
                        ref={botonCerrar}
                        type="button"
                        className="visor-pdf-cerrar"
                        onClick={cerrar}
                        aria-label="Cerrar visor"
                    >
                        ✕
                    </button>
                </header>

                <iframe
                    src={url}
                    title={`PDF ampliado: ${nombre}`}
                    className="visor-pdf-documento"
                />
            </section>
        </div>
    );
}

export default VisorPDF;
