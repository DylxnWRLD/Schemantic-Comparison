"""M-04, fase 4: comparación detallada de atributos.

Se analizan TODOS los pares de atributos de cada correspondencia candidata
entre relaciones (sección 1.2.4 de la tesis). Se conservan las evidencias
léxicas, semánticas cuando existan, y de participación en llaves. Esta fase
NO selecciona equivalencias definitivas ni clasifica divergencias COR/DIV.

Entrada: dos nx.MultiDiGraph generados por M-03 y la lista de candidatas
producida por M-04, fase 3.
"""

from __future__ import annotations

from itertools import product
from typing import Any, Mapping

import networkx as nx

from app.m04_comparacion.comparacion_lexica import (
    normalizar_nombre,
    similitud_jaro_winkler,
)


def obtener_atributos_relacion(grafo: nx.MultiDiGraph, id_relacion: str) -> list[dict]:
    """Recupera atributos por aristas de pertenencia, sin modificar el grafo."""
    if not isinstance(grafo, nx.MultiDiGraph):
        raise TypeError("Se esperaba un grafo nx.MultiDiGraph.")
    if id_relacion not in grafo or grafo.nodes[id_relacion].get("tipo") != "relacion":
        raise ValueError(f"La relación no existe en el grafo: {id_relacion!r}")

    atributos = []
    for id_atributo in grafo.successors(id_relacion):
        datos = grafo.nodes[id_atributo]
        if datos.get("tipo") != "atributo":
            continue
        if not any(
            arista.get("tipo") == "pertenencia"
            for arista in grafo[id_relacion][id_atributo].values()
        ):
            continue
        if datos.get("relacion") != id_relacion:
            raise ValueError(f"Atributo con relación inconsistente: {id_atributo!r}")
        atributos.append(
            {
                "id": id_atributo,
                "nombre": datos["nombre"],
                "es_pk": bool(datos.get("es_pk", False)),
                "es_fk": bool(datos.get("es_fk", False)),
            }
        )
    return atributos


def _componente_atributo(es_pk: bool, es_fk: bool) -> str:
    """Categoría de análisis sin perder los indicadores PK y FK independientes."""
    if es_pk and es_fk:
        return "ATR-PK/FK"
    if es_pk:
        return "ATR-PK"
    if es_fk:
        return "ATR-FK"
    return "ATR-NL"


def comparar_atributos(
    grafo_a: nx.MultiDiGraph,
    grafo_b: nx.MultiDiGraph,
    correspondencias_candidatas: list[dict],
    *,
    evidencias_semanticas: Mapping[tuple[str, str], Mapping[str, Any]] | None = None,
    consultar_semantica: bool = False,
) -> list[dict]:
    """Contrasta atributos de cada pareja de relaciones candidata.

    `evidencias_semanticas` es opcional, indexado por los identificadores de
    ATRIBUTOS: {(id_atr_a, id_atr_b): {"tipo": "equivalencia" |
    "relacion_semantica", "fuente": "...", "detalle": ...}}.

    Si consultar_semantica=True, consulta el adaptador compartido. No puede
    combinarse con evidencias_semanticas proporcionadas externamente.
    Sin evidencia, Psem=None. No inventa sinonimias ni decide qué atributo
    corresponde con cuál: esa selección se hará en la consolidación.
    """
    if not isinstance(grafo_a, nx.MultiDiGraph) or not isinstance(
        grafo_b, nx.MultiDiGraph
    ):
        raise TypeError("Ambos esquemas deben ser nx.MultiDiGraph.")
    if not isinstance(correspondencias_candidatas, list):
        raise TypeError(
            "Las correspondencias candidatas deben proporcionarse como lista."
        )
    if consultar_semantica and evidencias_semanticas is not None:
        raise ValueError(
            "Utiliza consultar_semantica=True o evidencias_semanticas, no ambos."
        )
    if consultar_semantica:
        from app.m04_comparacion.evidencia_semantica import (
            recuperar_evidencias_semanticas_atributos,
        )

        evidencias_semanticas = recuperar_evidencias_semanticas_atributos(
            grafo_a, grafo_b, correspondencias_candidatas
        )
    evidencias_semanticas = evidencias_semanticas or {}

    resultados = []
    for candidata in correspondencias_candidatas:
        rel_a = candidata["elemento_a"]
        rel_b = candidata["elemento_b"]
        atributos_a = obtener_atributos_relacion(grafo_a, rel_a)
        atributos_b = obtener_atributos_relacion(grafo_b, rel_b)
        parejas = []
        for a, b in product(atributos_a, atributos_b):
            nombre_a = normalizar_nombre(a["nombre"])
            nombre_b = normalizar_nombre(b["nombre"])
            evidencia = evidencias_semanticas.get((a["id"], b["id"]))
            p_sem = None
            if evidencia is not None:
                tipo = evidencia.get("tipo")
                fuente = evidencia.get("fuente")
                if tipo not in ("equivalencia", "relacion_semantica"):
                    raise ValueError(
                        f"Tipo de evidencia semántica no reconocido: {tipo!r}"
                    )
                if not isinstance(fuente, str) or not fuente.strip():
                    raise ValueError("La evidencia semántica debe indicar su fuente.")
                p_sem = 1.0 if tipo == "equivalencia" else 0.5

            diferencias = {}
            if a["es_pk"] != b["es_pk"]:
                diferencias["participacion_pk"] = {"a": a["es_pk"], "b": b["es_pk"]}
            if a["es_fk"] != b["es_fk"]:
                diferencias["participacion_fk"] = {"a": a["es_fk"], "b": b["es_fk"]}

            parejas.append(
                {
                    "elemento_a": a["id"],
                    "elemento_b": b["id"],
                    "nombre_a": a["nombre"],
                    "nombre_b": b["nombre"],
                    "componente_a": _componente_atributo(a["es_pk"], a["es_fk"]),
                    "componente_b": _componente_atributo(b["es_pk"], b["es_fk"]),
                    "estado": "par_por_evaluar",
                    "evidencias": {
                        "similitud_lexica": similitud_jaro_winkler(nombre_a, nombre_b),
                        "nombre_normalizado_a": nombre_a,
                        "nombre_normalizado_b": nombre_b,
                        "evidencia_semantica": (
                            dict(evidencia) if evidencia is not None else None
                        ),
                        "puntuacion_semantica": p_sem,
                        "es_pk_a": a["es_pk"],
                        "es_fk_a": a["es_fk"],
                        "es_pk_b": b["es_pk"],
                        "es_fk_b": b["es_fk"],
                        "diferencias_estructurales": diferencias,
                    },
                }
            )

        resultados.append(
            {
                "relacion_a": rel_a,
                "relacion_b": rel_b,
                "nombre_relacion_a": candidata["nombre_a"],
                "nombre_relacion_b": candidata["nombre_b"],
                "estado_relaciones": candidata.get("estado", "candidata_por_evaluar"),
                "cantidad_atributos_a": len(atributos_a),
                "cantidad_atributos_b": len(atributos_b),
                "parejas_atributos": parejas,
            }
        )
    return resultados


if __name__ == "__main__":
    from pathlib import Path
    from app.m02_extraccion.interpretador_esquema import interpretar_esquema
    from app.m03_modelado.constructor_grafo import construir_grafo
    from app.m04_comparacion.correspondencias_candidatas import (
        generar_correspondencias_candidatas,
    )

    raiz = Path(__file__).resolve().parents[2]
    # Cambia únicamente estos dos archivos ubicados en backend/tests/.
    archivo_a = "EjemploEsquema.pdf"
    archivo_b = "EjemploEsquema2.pdf"
    rutas = [raiz / "tests" / nombre for nombre in (archivo_a, archivo_b)]
    for ruta in rutas:
        if not ruta.is_file():
            raise FileNotFoundError(f"No se encontró: {ruta}")

    grafo_a, grafo_b = [construir_grafo(interpretar_esquema(ruta)) for ruta in rutas]
    candidatas = generar_correspondencias_candidatas(
        grafo_a, grafo_b, consultar_semantica=True
    )
    resultados = comparar_atributos(
        grafo_a, grafo_b, candidatas, consultar_semantica=True
    )

    print("\n--- FASE 4: COMPARACIÓN DETALLADA DE ATRIBUTOS ---")
    print("Esquema A:", archivo_a)
    print("Esquema B:", archivo_b)
    print("Relaciones candidatas:", len(candidatas))
    print("Recurso semántico compartido: activado")
    for r in resultados:
        print(
            f"\n{r['nombre_relacion_a']} ↔ {r['nombre_relacion_b']} "
            f"| {r['cantidad_atributos_a']} × {r['cantidad_atributos_b']} "
            f"= {len(r['parejas_atributos'])} parejas de atributos"
        )
        for p in r["parejas_atributos"]:
            e = p["evidencias"]
            cambios = ", ".join(e["diferencias_estructurales"]) or "ninguna"
            tipo_evidencia = (
                e["evidencia_semantica"].get("relacion", "evidencia disponible")
                if e["evidencia_semantica"]
                else "sin evidencia"
            )
            print(
                f"  {p['nombre_a']} ↔ {p['nombre_b']} | "
                f"SL={e['similitud_lexica']:.4f} | Psem={e['puntuacion_semantica']} | "
                f"A={p['componente_a']} B={p['componente_b']} | "
                f"Evidencia: {tipo_evidencia} | Diferencias de función: {cambios}"
            )
    print(
        "\nTotal de parejas de atributos evaluadas:",
        sum(len(r["parejas_atributos"]) for r in resultados),
    )
    print(
        "Las parejas mostradas son COMBINACIONES EVALUADAS, no correspondencias confirmadas."
    )

