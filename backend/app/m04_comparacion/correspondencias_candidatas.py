"""M-04, fase 3: integración de evidencias y candidatas exploratorias.

La tesis define C y las evidencias pero aún no formaliza candidato(...).
Esta versión permite evaluar el caso de estudio SIN asignar pesos o declarar
correspondencias definitivas. Selecciona unión de: evidencia semántica
respaldada, mejor evidencia estructural y mejor evidencia léxica (con empates)
para cada relación en A y B. Conserva la procedencia de la selección.
"""

from __future__ import annotations

import networkx as nx

from app.m04_comparacion.comparacion_lexica import comparar_nombres_relaciones
from app.m04_comparacion.comparacion_estructural import comparar_estructuras_relaciones


def generar_correspondencias_candidatas(
    grafo_a: nx.MultiDiGraph,
    grafo_b: nx.MultiDiGraph,
    *,
    consultar_semantica: bool = True,
    evidencias_semanticas: dict | None = None,
) -> list[dict]:
    """Genera alternativas preliminares: no consolida ni confirma equivalencias."""
    lexicos = comparar_nombres_relaciones(
        grafo_a,
        grafo_b,
        consultar_semantica=consultar_semantica,
        evidencias_semanticas=evidencias_semanticas,
    )
    estructurales = comparar_estructuras_relaciones(grafo_a, grafo_b)
    estructurales_por_par = {
        (r["elemento_a"], r["elemento_b"]): r for r in estructurales
    }
    if len(lexicos) != len(estructurales_por_par):
        raise ValueError(
            "Las fases léxica y estructural devolvieron parejas diferentes."
        )

    razones: dict[tuple[str, str], set[str]] = {}

    def agregar(par: tuple[str, str], razon: str) -> None:
        razones.setdefault(par, set()).add(razon)

    # Evidencia semántica respaldada: se conserva incluso sin semejanza textual.
    for r in lexicos:
        if r["puntuacion_semantica"] is not None:
            agregar((r["elemento_a"], r["elemento_b"]), "evidencia_semantica")

    # Ranking por canal y por lado. No se suman medidas heterogéneas.
    # Se conservan empates y los mejores de ambos lados para no forzar 1:1.
    for canal, registros, campo in (
        ("mejor_similitud_lexica", lexicos, "similitud_lexica"),
        ("mejor_coincidencia_estructural", estructurales, "cantidad_coincidencias"),
    ):
        for lado in ("elemento_a", "elemento_b"):
            grupos = {}
            for r in registros:
                grupos.setdefault(r[lado], []).append(r)
            for grupo in grupos.values():
                mejor_valor = max(r[campo] for r in grupo)
                for r in grupo:
                    if abs(r[campo] - mejor_valor) <= 1e-12:
                        agregar((r["elemento_a"], r["elemento_b"]), canal)

    candidatas = []
    for r in lexicos:
        par = (r["elemento_a"], r["elemento_b"])
        if par not in razones:
            continue
        e = estructurales_por_par[par]
        candidatas.append(
            {
                "elemento_a": par[0],
                "elemento_b": par[1],
                "componente": "REL",
                "nombre_a": r["nombre_a"],
                "nombre_b": r["nombre_b"],
                "estado": "candidata_por_evaluar",
                "razones_seleccion": sorted(razones[par]),
                "evidencias": {
                    "similitud_lexica": r["similitud_lexica"],
                    "evidencia_semantica": r["evidencia_semantica"],
                    "puntuacion_semantica": r["puntuacion_semantica"],
                    "indicadores_a": e["indicadores_a"],
                    "indicadores_b": e["indicadores_b"],
                    "coincidencias_estructurales": e["coincidencias"],
                    "diferencias_estructurales": e["diferencias"],
                    "cantidad_coincidencias_estructurales": e["cantidad_coincidencias"],
                },
            }
        )
    return candidatas


if __name__ == "__main__":
    from pathlib import Path
    from app.m02_extraccion.interpretador_esquema import interpretar_esquema
    from app.m03_modelado.constructor_grafo import construir_grafo

    raiz = Path(__file__).resolve().parents[2]
    # Cambia únicamente los archivos de prueba.
    archivo_a = "EjemploEsquema.pdf"
    archivo_b = "EjemploEsquema2.pdf"
    rutas = [raiz / "tests" / nombre for nombre in (archivo_a, archivo_b)]
    for ruta in rutas:
        if not ruta.is_file():
            raise FileNotFoundError(ruta)
    grafo_a, grafo_b = [construir_grafo(interpretar_esquema(ruta)) for ruta in rutas]
    candidatas = generar_correspondencias_candidatas(grafo_a, grafo_b)
    print("\n--- CORRESPONDENCIAS CANDIDATAS (NO DEFINITIVAS) ---")
    print("Esquema A:", archivo_a)
    print("Esquema B:", archivo_b)
    for c in candidatas:
        e = c["evidencias"]
        print(
            f"{c['nombre_a']} ↔ {c['nombre_b']} | "
            f"SL={e['similitud_lexica']:.4f} | "
            f"Psem={e['puntuacion_semantica']} | "
            f"IE={e['cantidad_coincidencias_estructurales']}/5 | "
            f"Razones: {', '.join(c['razones_seleccion'])}"
        )
    print("\nCandidatas:", len(candidatas))
    print(
        "Criterio exploratorio: mejores evidencias por canal y por cada lado, más evidencia semántica disponible."
    )
