"""M-04, fase 4: selección exploratoria de candidatas entre atributos.

Reutiliza la comparación detallada de atributos y el criterio bidireccional
utilizado para las relaciones en fase 3. Las alternativas se conservan por
*pareja candidata de relaciones*; no se confirman equivalencias ni se fuerzan
asignaciones 1:1. No se mezclan puntuaciones de naturaleza distinta.
"""

from __future__ import annotations

from collections import defaultdict
from typing import Any

import networkx as nx

from app.m04_comparacion.comparacion_atributos import comparar_atributos

CAMPOS_ESTRUCTURALES_ATR = (
    "participacion_pk",
    "participacion_fk",
    "referencias_salientes",
    "referencias_entrantes",
)


def indicadores_estructurales_atributo(
    grafo: nx.MultiDiGraph, identificador: str
) -> dict[str, int | bool]:
    """Obtiene características observables sin contar aristas de pertenencia."""
    if (
        identificador not in grafo
        or grafo.nodes[identificador].get("tipo") != "atributo"
    ):
        raise ValueError(f"No existe el atributo en el grafo: {identificador!r}")
    datos = grafo.nodes[identificador]
    salientes = sum(
        1
        for _, destino, arista in grafo.out_edges(identificador, data=True)
        if arista.get("tipo") == "dependencia_referencial"
        and grafo.nodes[destino].get("tipo") == "atributo"
    )
    entrantes = sum(
        1
        for origen, _, arista in grafo.in_edges(identificador, data=True)
        if arista.get("tipo") == "dependencia_referencial"
        and grafo.nodes[origen].get("tipo") == "atributo"
    )
    return {
        "participacion_pk": bool(datos.get("es_pk", False)),
        "participacion_fk": bool(datos.get("es_fk", False)),
        "referencias_salientes": salientes,
        "referencias_entrantes": entrantes,
    }


def generar_correspondencias_candidatas_atributos(
    grafo_a: nx.MultiDiGraph,
    grafo_b: nx.MultiDiGraph,
    correspondencias_candidatas: list[dict],
    *,
    consultar_semantica: bool = False,
    evidencias_semanticas: dict | None = None,
    resultados_comparacion: list[dict] | None = None,
) -> list[dict]:
    """Selecciona candidatas con los mejores valores por canal y por lado.

    La selección es la unión de:
    - pares con evidencia semántica respaldada (Psem no es None);
    - mejores valores de similitud léxica por atributo A y por atributo B;
    - mayor número de indicadores estructurales coincidentes por A y B.

    Los máximos se calculan *dentro de cada pareja de relaciones candidata*.
    Empates se conservan. No se utilizan umbrales, ponderaciones ni asignación
    exclusiva: una pareja es candidata, no una correspondencia confirmada.

    `resultados_comparacion` permite reutilizar la fase 4 ya ejecutada sin
    consultar WordNet otra vez; si se entrega, las otras dos opciones de
    evidencia semántica deben omitirse.
    """
    if not isinstance(grafo_a, nx.MultiDiGraph) or not isinstance(
        grafo_b, nx.MultiDiGraph
    ):
        raise TypeError("Ambos esquemas deben ser nx.MultiDiGraph.")
    if resultados_comparacion is not None and (
        consultar_semantica or evidencias_semanticas is not None
    ):
        raise ValueError(
            "No combines resultados_comparacion con nuevas consultas semánticas."
        )

    resultados = resultados_comparacion
    if resultados is None:
        resultados = comparar_atributos(
            grafo_a,
            grafo_b,
            correspondencias_candidatas,
            consultar_semantica=consultar_semantica,
            evidencias_semanticas=evidencias_semanticas,
        )

    candidatas: list[dict] = []
    for grupo in resultados:
        parejas = grupo["parejas_atributos"]
        razones: dict[tuple[str, str], set[str]] = defaultdict(set)
        datos_estructurales: dict[tuple[str, str], dict[str, Any]] = {}

        for pareja in parejas:
            par = (pareja["elemento_a"], pareja["elemento_b"])
            ie_a = indicadores_estructurales_atributo(grafo_a, par[0])
            ie_b = indicadores_estructurales_atributo(grafo_b, par[1])
            coinciden = [c for c in CAMPOS_ESTRUCTURALES_ATR if ie_a[c] == ie_b[c]]
            difieren = {
                c: {"a": ie_a[c], "b": ie_b[c]}
                for c in CAMPOS_ESTRUCTURALES_ATR
                if ie_a[c] != ie_b[c]
            }
            datos_estructurales[par] = {
                "indicadores_a": ie_a,
                "indicadores_b": ie_b,
                "coincidencias": coinciden,
                "diferencias": difieren,
                "cantidad_coincidencias": len(coinciden),
            }
            if pareja["evidencias"]["puntuacion_semantica"] is not None:
                razones[par].add("evidencia_semantica")

        # Misma estrategia que la fase 3: ranking independiente por canal
        # y por cada lado; los empates y las alternativas no se descartan.
        for canal in ("mejor_similitud_lexica", "mejor_coincidencia_estructural"):
            for lado in ("elemento_a", "elemento_b"):
                agrupadas: dict[str, list[dict]] = defaultdict(list)
                for pareja in parejas:
                    agrupadas[pareja[lado]].append(pareja)
                for alternativas in agrupadas.values():

                    def valor(p: dict) -> float:
                        if canal == "mejor_similitud_lexica":
                            return p["evidencias"]["similitud_lexica"]
                        return float(
                            datos_estructurales[(p["elemento_a"], p["elemento_b"])][
                                "cantidad_coincidencias"
                            ]
                        )

                    maximo = max(valor(p) for p in alternativas)
                    for p in alternativas:
                        if abs(valor(p) - maximo) <= 1e-12:
                            razones[(p["elemento_a"], p["elemento_b"])].add(canal)

        for pareja in parejas:
            par = (pareja["elemento_a"], pareja["elemento_b"])
            if par not in razones:
                continue
            estructura = datos_estructurales[par]
            evidencias = pareja["evidencias"]
            candidatas.append(
                {
                    "elemento_a": par[0],
                    "elemento_b": par[1],
                    "relacion_a": grupo["relacion_a"],
                    "relacion_b": grupo["relacion_b"],
                    "nombre_relacion_a": grupo["nombre_relacion_a"],
                    "nombre_relacion_b": grupo["nombre_relacion_b"],
                    "nombre_a": pareja["nombre_a"],
                    "nombre_b": pareja["nombre_b"],
                    "componente_a": pareja["componente_a"],
                    "componente_b": pareja["componente_b"],
                    "estado": "candidata_por_evaluar",
                    "razones_seleccion": sorted(razones[par]),
                    "evidencias": {
                        "similitud_lexica": evidencias["similitud_lexica"],
                        "puntuacion_semantica": evidencias["puntuacion_semantica"],
                        "evidencia_semantica": evidencias["evidencia_semantica"],
                        "indicadores_a": estructura["indicadores_a"],
                        "indicadores_b": estructura["indicadores_b"],
                        "coincidencias_estructurales": estructura["coincidencias"],
                        "diferencias_estructurales": estructura["diferencias"],
                        "cantidad_coincidencias_estructurales": estructura[
                            "cantidad_coincidencias"
                        ],
                    },
                }
            )
    return candidatas


if __name__ == "__main__":
    from pathlib import Path
    from app.m02_extraccion.interpretador_esquema import interpretar_esquema
    from app.m03_modelado.constructor_grafo import construir_grafo
    from app.m04_comparacion.correspondencias_candidatas import (
        generar_correspondencias_candidatas,
    )

    raiz = Path(__file__).resolve().parents[2]
    # Cambia únicamente los nombres de estos PDF, ubicados en backend/tests/.
    archivo_a = "EjemploEsquema.pdf"
    archivo_b = "EjemploEsquema2.pdf"
    rutas = [raiz / "tests" / nombre for nombre in (archivo_a, archivo_b)]
    for ruta in rutas:
        if not ruta.is_file():
            raise FileNotFoundError(f"No se encontró: {ruta}")

    grafo_a, grafo_b = [construir_grafo(interpretar_esquema(ruta)) for ruta in rutas]
    candidatas_relaciones = generar_correspondencias_candidatas(
        grafo_a, grafo_b, consultar_semantica=True
    )
    evaluaciones = comparar_atributos(
        grafo_a, grafo_b, candidatas_relaciones, consultar_semantica=True
    )
    candidatas_atributos = generar_correspondencias_candidatas_atributos(
        grafo_a,
        grafo_b,
        candidatas_relaciones,
        resultados_comparacion=evaluaciones,
    )

    print("\n--- FASE 4: CORRESPONDENCIAS CANDIDATAS DE ATRIBUTOS ---")
    print("Esquema A:", archivo_a)
    print("Esquema B:", archivo_b)
    print("Relaciones candidatas:", len(candidatas_relaciones))
    print(
        "Combinaciones evaluadas:",
        sum(len(g["parejas_atributos"]) for g in evaluaciones),
    )
    print("Candidatas de atributos:", len(candidatas_atributos))
    anterior = None
    for candidata in candidatas_atributos:
        par_relaciones = (candidata["relacion_a"], candidata["relacion_b"])
        if par_relaciones != anterior:
            anterior = par_relaciones
            print(
                f"\n{candidata['nombre_relacion_a']} ↔ {candidata['nombre_relacion_b']}"
            )
        evidencia = candidata["evidencias"]
        print(
            f"  {candidata['nombre_a']} ↔ {candidata['nombre_b']} | "
            f"SL={evidencia['similitud_lexica']:.4f} | "
            f"Psem={evidencia['puntuacion_semantica']} | "
            f"IE={evidencia['cantidad_coincidencias_estructurales']}/4 | "
            f"Razones: {', '.join(candidata['razones_seleccion'])}"
        )
    print("\nEstas son ALTERNATIVAS CANDIDATAS, no correspondencias confirmadas.")
