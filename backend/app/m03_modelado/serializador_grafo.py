
import json
from pathlib import Path

import networkx as nx


def serializar_grafo(grafo: nx.MultiDiGraph) -> dict:
    """
    Convierte el grafo a una estructura de diccionario
    compatible con JSON, sin modificar el grafo original.
    """

    if not isinstance(grafo, nx.MultiDiGraph):
        raise TypeError("Se esperaba un grafo nx.MultiDiGraph.")

    return nx.node_link_data(grafo)


def guardar_grafo_json(
    grafo: nx.MultiDiGraph,
    ruta_destino: Path,
) -> Path:
    """
    Guarda una copia auxiliar del grafo en formato JSON.
    """

    ruta_destino = Path(ruta_destino)

    # Obtener una representación serializable del grafo.
    datos = serializar_grafo(grafo)

    # Crear la carpeta de destino si no existe.
    ruta_destino.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    # Guardar los datos.
    with ruta_destino.open("w", encoding="utf-8") as archivo:
        json.dump(
            datos,
            archivo,
            ensure_ascii=False,
            indent=2,
        )

    return ruta_destino
