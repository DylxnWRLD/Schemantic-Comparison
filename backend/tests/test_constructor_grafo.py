
from pathlib import Path

import networkx as nx

from app.m02_extraccion.interpretador_esquema import interpretar_esquema
from app.m03_modelado.constructor_grafo import construir_grafo


CARPETA_TESTS = Path(__file__).resolve().parent


def cargar_grafo(nombre_pdf: str) -> nx.MultiDiGraph:
    """Construye un grafo a partir de un PDF de prueba."""

    ruta_pdf = CARPETA_TESTS / nombre_pdf

    esquema = interpretar_esquema(ruta_pdf)

    return construir_grafo(esquema)


# 1. Comprobar el tipo de grafo.
def test_tipo_grafo():
    grafo = cargar_grafo("EjemploEsquema4.pdf")

    assert isinstance(grafo, nx.MultiDiGraph)
    assert grafo.is_directed()


# 2. Comprobar la cantidad de nodos y aristas.
def test_cantidad_nodos_aristas():
    grafo = cargar_grafo("EjemploEsquema4.pdf")

    assert grafo.number_of_nodes() == 6
    assert grafo.number_of_edges() == 7


# 3. Comprobar que se conservan los atributos.
def test_atributos():
    grafo = cargar_grafo("EjemploEsquema4.pdf")

    producto = grafo.nodes["p1:Producto"]

    nombres = [
        atributo["nombre"]
        for atributo in producto["atributos"]
    ]

    assert len(nombres) == 7
    assert "id_producto" in nombres
    assert "id_administrador" in nombres
    assert "stock" in nombres


# 4. Comprobar las marcas PK y FK.
def test_llaves():
    grafo = cargar_grafo("EjemploEsquema9.pdf")

    orden = grafo.nodes["p3:ORDER"]

    assert orden["llave_primaria"] == [
        "ID",
        "order-num",
    ]

    atributo_id = next(
        atributo
        for atributo in orden["atributos"]
        if atributo["nombre"] == "ID"
    )

    assert atributo_id["es_pk"] is True
    assert atributo_id["es_fk"] is True


# 5. Comprobar múltiples aristas.
def test_multiples_aristas():
    grafo = cargar_grafo("EjemploEsquema4.pdf")

    aristas = grafo.get_edge_data(
        "p1:Pedido",
        "p1:Trabajador",
    )

    assert aristas is not None
    assert len(aristas) == 2

    atributos_origen = {
        datos["atributo_origen"]
        for datos in aristas.values()
    }

    assert atributos_origen == {
        "id_ventaonline",
        "id_repartidor",
    }


# 6. Comprobar la orientación de las referencias.
def test_direccion_referencias():
    grafo = cargar_grafo("EjemploEsquema9.pdf")

    assert grafo.has_edge("p1:VINO", "p1:GUÍA")
    assert grafo.has_edge("p1:VINO", "p1:CONCURSO")

    assert not grafo.has_edge("p1:GUÍA", "p1:VINO")


# 7. Comprobar las observaciones.
def test_observaciones():
    grafo = cargar_grafo("EjemploEsquema9.pdf")

    observaciones = grafo.graph["observaciones"]

    assert any(
        observacion["tipo"] == "fk_sin_referencia"
        and observacion["relacion"] == "CONTAINS"
        and observacion["atributo"] == "order-num"
        for observacion in observaciones
    )


# 8. Comprobar la conservación global de atributos.
def test_total_atributos():
    grafo = cargar_grafo("EjemploEsquema9.pdf")

    total = sum(
        len(datos["atributos"])
        for _, datos in grafo.nodes(data=True)
    )

    assert total == 45


# 9. Comprobar que no se inventan nodos.
def test_referencia_incompleta():
    esquema = {
        "documento": "prueba.pdf",
        "relaciones": [],
        "dependencias_referenciales": [
            {
                "pagina": 1,
                "relacion_origen": "A",
                "atributo_origen": "id_b",
                "relacion_destino": "B",
                "atributo_destino": "id",
                "conexion_completa": False,
                "evidencia": {},
            }
        ],
        "observaciones": [],
    }

    grafo = construir_grafo(esquema)

    assert grafo.number_of_nodes() == 0
    assert grafo.number_of_edges() == 0

    assert len(
        grafo.graph["referencias_no_modeladas"]
    ) == 1


# 10. Detectar una candidata de referencia compuesta.
def test_referencia_compuesta_candidata():
    grafo = cargar_grafo("EjemploEsquema9.pdf")

    candidatas = grafo.graph["referencias_compuestas_candidatas"]

    assert len(candidatas) == 1

    referencia = candidatas[0]

    assert referencia["relacion_origen"] == "p1:VINO"
    assert referencia["relacion_destino"] == "p1:CONCURSO"

    assert referencia["atributos_origen"] == [
        "Edición Concurso",
        "Nombre Concurso",
    ]

    assert referencia["atributos_destino"] == [
        "Edición",
        "Nombre",
    ]

    assert referencia["estado"] == "candidata"


# 11. No confundir aristas múltiples con FK compuesta.
def test_aristas_multiples_no_son_compuestas():
    grafo = cargar_grafo("EjemploEsquema4.pdf")

    candidatas = grafo.graph["referencias_compuestas_candidatas"]

    assert candidatas == []

    assert len(
        grafo.get_edge_data("p1:Pedido", "p1:Trabajador")
    ) == 2
