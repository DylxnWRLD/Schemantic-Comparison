"""M-04, fase 2: indicadores estructurales preliminares de relaciones.

IE(v) = (|A|, |K|, d_entrada, d_salida, |N|), según cap. 3.
Se cuentan referencias *entre relaciones*, no aristas de pertenencia.
La comparación indica coincidencias, sin inferir equivalencias conceptuales.
"""

from __future__ import annotations

from itertools import product
import networkx as nx

CAMPOS = (
    "cantidad_atributos",
    "cantidad_pk",
    "referencias_entrantes",
    "referencias_salientes",
    "relaciones_vecinas",
)


def obtener_indicadores_estructurales(grafo: nx.MultiDiGraph) -> dict[str, dict]:
    """Obtiene los cinco indicadores de cada relación, sin modificar el grafo."""
    if not isinstance(grafo, nx.MultiDiGraph):
        raise TypeError("Se esperaba un grafo nx.MultiDiGraph.")

    relaciones = {
        identificador: datos
        for identificador, datos in grafo.nodes(data=True)
        if datos.get("tipo") == "relacion"
    }
    indicadores = {}
    for identificador, datos in relaciones.items():
        atributos = {
            sucesor
            for sucesor in grafo.successors(identificador)
            if grafo.nodes[sucesor].get("tipo") == "atributo"
            and any(
                d.get("tipo") == "pertenencia"
                for d in grafo[identificador][sucesor].values()
            )
        }
        indicadores[identificador] = {
            "nombre": datos["nombre"],
            "cantidad_atributos": len(atributos),
            "cantidad_pk": len(datos.get("llave_primaria") or []),
            "referencias_entrantes": 0,
            "referencias_salientes": 0,
            "relaciones_vecinas": 0,
        }

    vecinos = {identificador: set() for identificador in relaciones}
    for origen, destino, datos in grafo.edges(data=True):
        if datos.get("tipo") != "dependencia_referencial":
            continue
        origen_rel = grafo.nodes[origen].get("relacion")
        destino_rel = grafo.nodes[destino].get("relacion")
        if origen_rel not in relaciones or destino_rel not in relaciones:
            continue
        indicadores[origen_rel]["referencias_salientes"] += 1
        indicadores[destino_rel]["referencias_entrantes"] += 1
        vecinos[origen_rel].add(destino_rel)
        vecinos[destino_rel].add(origen_rel)
    for identificador in relaciones:
        indicadores[identificador]["relaciones_vecinas"] = len(vecinos[identificador])
    return indicadores


def comparar_estructuras_relaciones(
    grafo_a: nx.MultiDiGraph,
    grafo_b: nx.MultiDiGraph,
) -> list[dict]:
    """Compara todas las parejas de relaciones y devuelve evidencias observables.

    'cantidad_coincidencias' (0..5) es un conteo descriptivo, NO una
    puntuación semántica ni un umbral de correspondencia.
    """
    indicadores_a = obtener_indicadores_estructurales(grafo_a)
    indicadores_b = obtener_indicadores_estructurales(grafo_b)
    resultados = []
    for (id_a, ie_a), (id_b, ie_b) in product(
        indicadores_a.items(), indicadores_b.items()
    ):
        coincidencias = [campo for campo in CAMPOS if ie_a[campo] == ie_b[campo]]
        diferencias = {
            campo: {"a": ie_a[campo], "b": ie_b[campo]}
            for campo in CAMPOS
            if ie_a[campo] != ie_b[campo]
        }
        resultados.append(
            {
                "elemento_a": id_a,
                "elemento_b": id_b,
                "componente": "REL",
                "nombre_a": ie_a["nombre"],
                "nombre_b": ie_b["nombre"],
                "indicadores_a": {campo: ie_a[campo] for campo in CAMPOS},
                "indicadores_b": {campo: ie_b[campo] for campo in CAMPOS},
                "coincidencias": coincidencias,
                "diferencias": diferencias,
                "cantidad_coincidencias": len(coincidencias),
            }
        )
    return resultados


if __name__ == "__main__":
    from pathlib import Path
    from app.m02_extraccion.interpretador_esquema import interpretar_esquema
    from app.m03_modelado.constructor_grafo import construir_grafo

    raiz = Path(__file__).resolve().parents[2]
    # Cambia únicamente estos nombres; archivos ubicados en backend/tests/.
    archivo_a = "EjemploEsquema.pdf"
    archivo_b = "EjemploEsquema2.pdf"
    rutas = [raiz / "tests" / nombre for nombre in (archivo_a, archivo_b)]
    for ruta in rutas:
        if not ruta.is_file():
            raise FileNotFoundError(ruta)
    grafo_a, grafo_b = [construir_grafo(interpretar_esquema(ruta)) for ruta in rutas]
    print("\n--- INDICADORES DE A ---")
    for nombre, ie in (
        (d["nombre"], d) for d in obtener_indicadores_estructurales(grafo_a).values()
    ):
        print(nombre, tuple(ie[c] for c in CAMPOS))
    print("\n--- INDICADORES DE B ---")
    for nombre, ie in (
        (d["nombre"], d) for d in obtener_indicadores_estructurales(grafo_b).values()
    ):
        print(nombre, tuple(ie[c] for c in CAMPOS))
    print("\n--- COMPARACIÓN ESTRUCTURAL POR PAREJA ---")
    for r in comparar_estructuras_relaciones(grafo_a, grafo_b):
        print(
            f"{r['nombre_a']} ↔ {r['nombre_b']} | "
            f"Coincidencias: {r['cantidad_coincidencias']}/5 | "
            f"Coinciden: {', '.join(r['coincidencias']) or 'ninguna'}"
        )
