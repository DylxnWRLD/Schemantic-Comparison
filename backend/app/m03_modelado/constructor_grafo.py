from pathlib import Path

import networkx as nx
import matplotlib.pyplot as plt

from app.m02_extraccion.interpretador_esquema import interpretar_esquema




def identificar_referencias_compuestas(grafo: nx.MultiDiGraph) -> list[dict]:
    """
    Identifica agrupaciones candidatas de referencias
    que cubren una llave primaria compuesta.
    """

    candidatas = []

    # Recorrer cada relación del grafo.
    for destino, datos_destino in grafo.nodes(data=True):

        llave_primaria = datos_destino["llave_primaria"]

        # Solo interesan llaves primarias compuestas.
        if len(llave_primaria) < 2:
            continue

        # Revisar las relaciones que apuntan al destino.
        for origen in grafo.predecessors(destino):

            conexiones = grafo.get_edge_data(origen, destino)

            pares = {}

            for identificador, datos in conexiones.items():

                atributo_origen = datos["atributo_origen"]
                atributo_destino = datos["atributo_destino"]

                # Solo considerar componentes de la PK.
                if atributo_destino not in llave_primaria:
                    continue

                # Verificar la marca de FK en el origen.
                atributos_origen = grafo.nodes[origen]["atributos"]

                es_fk = any(
                    atributo["nombre"] == atributo_origen and atributo["es_fk"]
                    for atributo in atributos_origen
                )

                if not es_fk:
                    continue

                pares.setdefault(atributo_destino, []).append(
                    {
                        "atributo_origen": atributo_origen,
                        "atributo_destino": atributo_destino,
                        "arista": identificador,
                    }
                )

            # Exigir exactamente una asociación por cada
            # componente de la llave primaria.
            if any(len(pares.get(atributo, [])) != 1 for atributo in llave_primaria):
                continue

            componentes = [pares[atributo][0] for atributo in llave_primaria]

            atributos_origen = [
                componente["atributo_origen"] for componente in componentes
            ]

            # Evitar repetir un mismo atributo de origen.
            if len(set(atributos_origen)) != len(atributos_origen):
                continue

            candidatas.append(
                {
                    "relacion_origen": origen,
                    "relacion_destino": destino,
                    "atributos_origen": atributos_origen,
                    "atributos_destino": llave_primaria.copy(),
                    "componentes": componentes,
                    "estado": "candidata",
                }
            )

    return candidatas


def construir_grafo(esquema: dict) -> nx.MultiDiGraph:
    """
    Construye un grafo dirigido etiquetado a partir
    de la interpretación de un esquema relacional.
    """

    grafo = nx.MultiDiGraph()

    # 1. Guardar información general del esquema.
    grafo.graph["documento"] = esquema["documento"]
    grafo.graph["observaciones"] = esquema.get("observaciones", [])
    grafo.graph["referencias_no_modeladas"] = []

    # 2. Crear los nodos correspondientes a las relaciones.
    for relacion in esquema["relaciones"]:

        nombre = relacion["nombre"]
        pagina = relacion["pagina"]

        identificador = f"p{pagina}:{nombre}"

        if grafo.has_node(identificador):
            raise ValueError(f"Relación duplicada: {identificador}")

        grafo.add_node(
            identificador,
            tipo="relacion",
            nombre=nombre,
            pagina=pagina,
            atributos=[atributo.copy() for atributo in relacion["atributos"]],
            llave_primaria=relacion["llave_primaria"].copy(),
            coordenadas=relacion["coordenadas"],
        )

    # 3. Crear las aristas correspondientes a referencias.
    for referencia in esquema["dependencias_referenciales"]:

        pagina = referencia["pagina"]

        origen = f"p{pagina}:{referencia['relacion_origen']}"

        destino = f"p{pagina}:{referencia['relacion_destino']}"

        # No crear una referencia sin evidencia suficiente.
        if (
            not referencia["conexion_completa"]
            or not grafo.has_node(origen)
            or not grafo.has_node(destino)
            or not referencia["atributo_origen"]
            or not referencia["atributo_destino"]
        ):
            
            grafo.graph["referencias_no_modeladas"].append(referencia.copy())
            continue

        grafo.add_edge(
            origen,
            destino,
            tipo="dependencia_referencial",
            atributo_origen=referencia["atributo_origen"],
            atributo_destino=referencia["atributo_destino"],
            pagina=pagina,
            evidencia=referencia["evidencia"].copy(),
        )

    # 4. Identificar posibles referencias compuestas.
    grafo.graph["referencias_compuestas_candidatas"] = (
        identificar_referencias_compuestas(grafo)
    )

    return grafo


def visualizar_grafo(grafo):
    plt.figure(figsize=(16, 11))

    posiciones = nx.spring_layout(
        grafo,
        seed=42,
        k=1.5,
        iterations=150
    )

    etiquetas = {}

    for nodo, datos in grafo.nodes(data=True):

        nombre = datos["nombre"]

        atributos_texto = []

        for atributo in datos["atributos"]:

            nombre_atributo = atributo["nombre"]

            marcas = []

            if atributo["es_pk"]:
                marcas.append("PK")

            if atributo["es_fk"]:
                marcas.append("FK")

            if marcas:
                nombre_atributo += f" ({', '.join(marcas)})"

            atributos_texto.append(nombre_atributo)

        etiquetas[nodo] = (
            nombre
            + "\n──────────\n"
            + "\n".join(atributos_texto)
        )

    nx.draw_networkx_nodes(
        grafo,
        posiciones,
        node_size=8500,
        node_color="#DCEBFA",
        edgecolors="#0068B7",
        node_shape="s"
    )

    nx.draw_networkx_edges(
        grafo,
        posiciones,
        arrows=True,
        arrowsize=20,
        edge_color="#555555",
        node_size=8500
    )

    nx.draw_networkx_labels(
        grafo,
        posiciones,
        labels=etiquetas,
        font_size=8,
        font_color="#222222"
    )

    plt.title("Representación del esquema relacional")
    plt.axis("off")
    plt.tight_layout()
    plt.show()


if __name__ == "__main__":

    raiz_backend = Path(__file__).resolve().parents[2]

    ruta_pdf = raiz_backend / "tests" / "EjemploEsquema9.pdf"

    esquema = interpretar_esquema(ruta_pdf)
    grafo = construir_grafo(esquema)
    
    visualizar_grafo(grafo)

    print("\n--- GRAFO DEL ESQUEMA ---")

    print("Documento:", grafo.graph["documento"])
    print("Nodos:", grafo.number_of_nodes())
    print("Aristas:", grafo.number_of_edges())

    print("\n--- NODOS ---")

    for identificador, datos in grafo.nodes(data=True):

        print(f"\nRELACIÓN: {identificador}")

        print("Llave primaria:", datos["llave_primaria"])

        print("Atributos:")

        for atributo in datos["atributos"]:
            print(
                f"  - {atributo['nombre']} "
                f"| PK: {atributo['es_pk']} "
                f"| FK: {atributo['es_fk']}"
            )

    print("\n--- OBSERVACIONES ---")

    for observacion in grafo.graph["observaciones"]:
        print(observacion)
        
    print("\n--- REFERENCIAS COMPUESTAS CANDIDATAS ---")

    for referencia in grafo.graph["referencias_compuestas_candidatas"]:
        print(
            referencia["relacion_origen"],
            referencia["atributos_origen"],
            "→",
            referencia["relacion_destino"],
            referencia["atributos_destino"],
        )
