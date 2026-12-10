import { NOMBRES_COMPONENTES, type Categoria, type ComponenteVista, type RegistroVista } from "./types";
import type { GrafoSerializado } from "../../types/grafo";
import ItemResultado from "./ItemResultado";

type Props = {
    categoriaActual: Categoria; 
    componenteActual: string; 
    cambiarComponente: (componente: string) => void;
    componentesDisponibles: ComponenteVista[]; 
    registrosFiltrados: RegistroVista[]; 
    total: number;
    seleccionado: RegistroVista | null; seleccionar: (id: string) => void;
    grafoA: GrafoSerializado | null; grafoB: GrafoSerializado | null;
};
export default function ListadoResultados({ categoriaActual, componenteActual, cambiarComponente, componentesDisponibles, registrosFiltrados, total, seleccionado, seleccionar, grafoA, grafoB }: Props) {
    return (
        <div className="resultados-listado">
            <div className="resultados-listado-cabecera">
                <h2>{categoriaActual}</h2>

                <label htmlFor="filtro-resultados">
                    Componente
                </label>

                <select
                    id="filtro-resultados"
                    value={componenteActual}
                    onChange={(evento) =>
                        cambiarComponente(evento.target.value)
                    }
                >
                    <option value="Todos">
                        Todos los componentes
                    </option>

                    {componentesDisponibles.map((componente) => (
                        <option
                            key={componente}
                            value={componente}
                        >
                            {NOMBRES_COMPONENTES[componente]}
                        </option>
                    ))}
                </select>

                <p className="resultados-nota">
                    Mostrando {registrosFiltrados.length} de{" "}
                    {total} resultados.
                </p>
            </div>
            <div className="resultados-lista-items">
                {registrosFiltrados.length === 0 ? <p className="resultados-vacio">No se identificaron resultados para el componente seleccionado.</p> : registrosFiltrados.map(registro => (
                    <ItemResultado key={registro.id} registro={registro} grafoA={grafoA} grafoB={grafoB} activo={seleccionado?.id === registro.id} seleccionar={() => seleccionar(registro.id)} />
                ))}
            </div>
        </div>
    );
}
