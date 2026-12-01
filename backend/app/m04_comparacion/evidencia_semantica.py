"""M-04: adaptador de recursos semánticos externos.

Expone una única interfaz estable hacia la comparación léxica. Para sustituir
WordNet, modificar únicamente este archivo y mantener el contrato de salida.
"""

from __future__ import annotations

from itertools import product
from typing import Any

# Punto único de configuración: no requiere modificar comparacion_lexica.py.
RECURSO_SEMANTICO = "wordnet"


def _wordnet():
    try:
        from nltk.corpus import wordnet as wn

        # Verificar los corpora de manera explícita para ofrecer un error claro.
        wn.synsets("estudiante", lang="spa")
        return wn
    except ImportError as exc:
        raise RuntimeError("Falta NLTK. Instala con: pip install nltk") from exc
    except LookupError as exc:
        raise RuntimeError(
            "Faltan los corpus WordNet/OMW. Ejecuta desde Python: "
            "import nltk; nltk.download('wordnet'); nltk.download('omw-2.0')"
        ) from exc


def _sentidos(wn: Any, termino: str) -> list[Any]:
    """Consulta sentidos en español; no infiere sentidos no presentes."""
    termino = termino.strip().lower().replace(" ", "_")
    if not termino:
        return []
    return wn.synsets(termino, lang="spa")


def buscar_evidencia_wordnet(nombre_a: str, nombre_b: str) -> dict | None:
    """Devuelve evidencia con procedencia o None si WordNet no la respalda.

    - 'equivalencia': comparten al menos un synset (sinonimia potencial).
    - 'relacion_semantica': existe una relación DIRECTA hiperónimo/hipónimo.
    - Ningún caso: None. No se confunde con ausencia de equivalencia.
    Los sentidos pueden ser polisémicos: se conservan para revisión contextual.
    """
    from app.m04_comparacion.comparacion_lexica import normalizar_nombre

    wn = _wordnet()
    a = normalizar_nombre(nombre_a)
    b = normalizar_nombre(nombre_b)
    sentidos_a = _sentidos(wn, a)
    sentidos_b = _sentidos(wn, b)
    if not sentidos_a or not sentidos_b:
        return None

    comunes = sorted(set(sentidos_a) & set(sentidos_b), key=lambda s: s.name())
    if comunes:
        return {
            "tipo": "equivalencia",
            "fuente": "Open Multilingual WordNet (NLTK)",
            "relacion": "synset_compartido",
            "synsets": [s.name() for s in comunes],
            "terminos_consultados": [a, b],
            "advertencia": "Coincidencia de sentido léxico; requiere desambiguación contextual.",
        }

    relaciones = []
    for sa, sb in product(sentidos_a, sentidos_b):
        if sb in sa.hypernyms():
            relaciones.append(
                {
                    "synset_a": sa.name(),
                    "synset_b": sb.name(),
                    "direccion": "a_es_hiponimo_de_b",
                }
            )
        elif sa in sb.hypernyms():
            relaciones.append(
                {
                    "synset_a": sa.name(),
                    "synset_b": sb.name(),
                    "direccion": "b_es_hiponimo_de_a",
                }
            )

    if relaciones:
        return {
            "tipo": "relacion_semantica",
            "fuente": "Open Multilingual WordNet (NLTK)",
            "relacion": "hiperonimia_directa",
            "conexiones": relaciones,
            "terminos_consultados": [a, b],
            "advertencia": "Relación entre sentidos posibles; requiere desambiguación contextual.",
        }
    return None


def recuperar_evidencias_wordnet(grafo_a, grafo_b) -> dict[tuple[str, str], dict]:
    """Recupera evidencias para pares de vértices relación de dos MultiDiGraph."""
    import networkx as nx

    if not isinstance(grafo_a, nx.MultiDiGraph) or not isinstance(
        grafo_b, nx.MultiDiGraph
    ):
        raise TypeError("Ambas entradas deben ser nx.MultiDiGraph.")

    # Validación anticipada para no fallar a mitad de la comparación.
    _wordnet()
    relaciones_a = [
        (i, d["nombre"])
        for i, d in grafo_a.nodes(data=True)
        if d.get("tipo") == "relacion"
    ]
    relaciones_b = [
        (i, d["nombre"])
        for i, d in grafo_b.nodes(data=True)
        if d.get("tipo") == "relacion"
    ]
    evidencias = {}
    for (ida, na), (idb, nb) in product(relaciones_a, relaciones_b):
        evidencia = buscar_evidencia_wordnet(na, nb)
        if evidencia is not None:
            evidencias[(ida, idb)] = evidencia
    return evidencias


def recuperar_evidencias_semanticas(grafo_a, grafo_b) -> dict[tuple[str, str], dict]:
    """Consulta el recurso configurado y devuelve evidencias por pareja.

    Contrato estable: {(id_a, id_b): {"tipo": "equivalencia" |
    "relacion_semantica", "fuente": str, ...}}. La ausencia de una pareja
    indica evidencia insuficiente y deja Psem en None.

    Añadir nuevos proveedores aquí, manteniendo la misma estructura.
    """
    if RECURSO_SEMANTICO == "wordnet":
        return recuperar_evidencias_wordnet(grafo_a, grafo_b)
    raise ValueError(f"Recurso semántico no configurado: {RECURSO_SEMANTICO!r}")


def recuperar_evidencias_semanticas_atributos(
    grafo_a, grafo_b, correspondencias_candidatas
) -> dict[tuple[str, str], dict]:
    """Consulta el mismo proveedor para pares de atributos de relaciones candidatas.

    Contrato: {(id_atributo_a, id_atributo_b): evidencia}. Se comprueba
    el nombre COMPLETO, incluido en identificadores compuestos, sin inferir
    equivalencias a partir de tokens aislados, como ``id`` o ``nombre``.
    """
    import networkx as nx
    from itertools import product

    if not isinstance(grafo_a, nx.MultiDiGraph) or not isinstance(
        grafo_b, nx.MultiDiGraph
    ):
        raise TypeError("Ambas entradas deben ser nx.MultiDiGraph.")
    if RECURSO_SEMANTICO != "wordnet":
        raise ValueError(f"Recurso semántico no configurado: {RECURSO_SEMANTICO!r}")
    if not correspondencias_candidatas:
        return {}
    _wordnet()  # Detectar corpus faltantes antes de iniciar.
    evidencia_por_par = {}
    cache_nombres = {}

    def atributos(grafo, identificador):
        if (
            identificador not in grafo
            or grafo.nodes[identificador].get("tipo") != "relacion"
        ):
            raise ValueError(f"Relación candidata no encontrada: {identificador!r}")
        for id_atributo in grafo.successors(identificador):
            datos = grafo.nodes[id_atributo]
            if datos.get("tipo") != "atributo":
                continue
            if not any(
                arista.get("tipo") == "pertenencia"
                for arista in grafo[identificador][id_atributo].values()
            ):
                continue
            yield (id_atributo, datos["nombre"])

    for candidata in correspondencias_candidatas:
        pares = product(
            atributos(grafo_a, candidata["elemento_a"]),
            atributos(grafo_b, candidata["elemento_b"]),
        )
        for (id_a, nombre_a), (id_b, nombre_b) in pares:
            pareja_nombres = (nombre_a, nombre_b)
            if pareja_nombres not in cache_nombres:
                cache_nombres[pareja_nombres] = buscar_evidencia_wordnet(
                    nombre_a, nombre_b
                )
            evidencia = cache_nombres[pareja_nombres]
            if evidencia is not None:
                evidencia_por_par[(id_a, id_b)] = evidencia
    return evidencia_por_par
