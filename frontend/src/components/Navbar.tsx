
import "../styles/Navbar.css";

type NavbarProps = {
    paginaActual: string;
    volver?: () => void;
};

function Navbar({ paginaActual, volver }: NavbarProps) {
    return (
        <header className="navbar">
            {volver && (
                <button
                    type="button"
                    className="navbar-volver"
                    onClick={volver}
                    aria-label="Regresar a la pantalla anterior"
                    title="Regresar"
                >
                    <svg
                        width="22"
                        height="22"
                        viewBox="0 0 24 24"
                        fill="none"
                        stroke="currentColor"
                        strokeWidth="2.5"
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        aria-hidden="true"
                    >
                        <path d="M19 12H5" />
                        <path d="M12 19l-7-7 7-7" />
                    </svg>
                </button>
            )}

            <div className="navbar-titulo">
                COMPARADOR DE ESQUEMAS RELACIONALES
            </div>

            <div className="navbar-indicador">
                {paginaActual}
            </div>
        </header>
    );
}

export default Navbar;
