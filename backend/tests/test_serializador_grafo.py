
import json

import networkx as nx

from app.m03_modelado.constructor_grafo import construir_grafo
from app.m03_modelado.serializador_grafo import (
    serializar_grafo,
    guardar_grafo_json,
)


def crear_grafo_prueba():
    esquema = {
        "documento": "prueba.pdf",
        "relaciones": [
            {
                "nombre": "Alumno",
                "pagina": 1,
                "coordenadas": (0, 0, 100, 100),
                "atributos": [
                    {
                        "nombre": "id",
                        "es_pk": True,
                        "es_fk": False,
                        "coordenadas": (10, 10, 30, 20),
                    }
                ],
                "llave_primaria": ["id"],
            }
        ],
        "dependencias_referenciales": [],
        "observaciones": [],
    }

    return construir_grafo(esquema)


# 1. Verificar la serialización.
def test_serializar_grafo():
    grafo = crear_grafo_prueba()

    datos = serializar_grafo(grafo)

    assert isinstance(datos, dict)
    assert datos["directed"] is True
    assert datos["multigraph"] is True

    assert len(datos["nodes"]) == 1


# 2. Verificar que se conserva la información.
def test_conservar_atributos():
    grafo = crear_grafo_prueba()

    datos = serializar_grafo(grafo)

    nodo = datos["nodes"][0]

    assert nodo["nombre"] == "Alumno"
    assert nodo["llave_primaria"] == ["id"]
    assert nodo["atributos"][0]["nombre"] == "id"


# 3. Verificar que el grafo original no se modifica.
def test_grafo_original():
    grafo = crear_grafo_prueba()

    serializar_grafo(grafo)

    assert isinstance(grafo, nx.MultiDiGraph)
    assert grafo.number_of_nodes() == 1

    assert grafo.has_node("p1:Alumno")


# 4. Verificar la creación del archivo JSON.
def test_guardar_json(tmp_path):
    grafo = crear_grafo_prueba()

    destino = tmp_path / "grafo.json"

    guardar_grafo_json(grafo, destino)

    assert destino.exists()

    with destino.open("r", encoding="utf-8") as archivo:
        datos = json.load(archivo)

    assert datos["graph"]["documento"] == "prueba.pdf"
    assert len(datos["nodes"]) == 1


# 5. Verificar que las aristas pueden recuperarse.
def test_conservar_aristas():
    grafo = nx.MultiDiGraph()

    grafo.add_node("A", nombre="Alumno")
    grafo.add_node("B", nombre="Grupo")

    grafo.add_edge(
        "A",
        "B",
        atributo_origen="id_grupo",
        atributo_destino="id",
    )

    datos = serializar_grafo(grafo)

    grafo_recuperado = nx.node_link_graph(datos)

    assert isinstance(grafo_recuperado, nx.MultiDiGraph)
    assert grafo_recuperado.has_edge("A", "B")

    arista = list(
        grafo_recuperado.get_edge_data("A", "B").values()
    )[0]

    assert arista["atributo_origen"] == "id_grupo"
    assert arista["atributo_destino"] == "id"
