import { 
    CATEGORIAS, 
    type Categoria, 
    type RegistroVista 
} from "./types";

type Props = { 
    registros: RegistroVista[]; 
    categoriaActual: Categoria; 
    cambiarCategoria: (categoria: Categoria) => void 
};

export default function PestanasResultados({ registros, categoriaActual, cambiarCategoria }: Props) {
    return (
        <nav
            className="resultados-pestanas"
            aria-label="Categorías de resultados"
        >
            {CATEGORIAS.map((categoria) => {
                const cantidad = registros.filter(
                    (registro) => registro.categoria === categoria
                ).length;

                return (
                    <button
                        key={categoria}
                        type="button"
                        className={
                            categoriaActual === categoria ? "activa" : ""
                        }
                        aria-pressed={categoriaActual === categoria}
                        onClick={() => cambiarCategoria(categoria)}
                    >
                        {categoria} ({cantidad})
                    </button>
                );
            })}
        </nav>
    );
}
