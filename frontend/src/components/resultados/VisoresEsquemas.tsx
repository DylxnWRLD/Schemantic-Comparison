
import type { GrafoSerializado } from "../../types/grafo";
import type { RegistroVista } from "./types";
import EsquemaReconstruido from "../EsquemaReconstruido";

type VisoresProps = {
    archivoA: File | null;
    archivoB: File | null;
    grafoA: GrafoSerializado | null;
    grafoB: GrafoSerializado | null;
    seleccionado: RegistroVista | null;
};

type VisorProps = {
    archivo: File | null;
    grafo: GrafoSerializado | null;
    lado: "A" | "B";
    elementoResaltado: string | null;
};

function Visor({ archivo, grafo, lado, elementoResaltado }: VisorProps) {
    return (
        <div className="resultados-documento">
            <h2>Esquema reconstruido {lado}</h2>

            <div className="resultados-marco-pdf">
                {grafo ? (
                    <EsquemaReconstruido grafo={grafo} elementoResaltado={elementoResaltado} />
                ) : (
                    <p>Representación del esquema no disponible.</p>
                )}
            </div>

            <span>{archivo?.name ?? "Sin archivo"}</span>
        </div>
    );
}

export default function VisoresEsquemas({
    archivoA,
    archivoB,
    grafoA,
    grafoB,
    seleccionado,
}: VisoresProps) {
    return (
        <section className="resultados-documentos">
            <Visor
                archivo={archivoA}
                grafo={grafoA}
                lado="A"
                elementoResaltado={seleccionado?.elementoA ?? null}
            />

            <Visor
                archivo={archivoB}
                grafo={grafoB}
                lado="B"
                elementoResaltado={seleccionado?.elementoB ?? null}
            />
        </section>
    );
}
