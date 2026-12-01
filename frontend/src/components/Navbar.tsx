
import "../styles/Navbar.css";

type NavbarProps = {
    paginaActual: string;
};

function Navbar({ paginaActual }: NavbarProps) {
    return (
        <header className="navbar">
            <div className="navbar-titulo">
                Schemantic Comparison
            </div>

            <div className="navbar-indicador">
                {paginaActual}
            </div>
        </header>
    );
}

export default Navbar;
