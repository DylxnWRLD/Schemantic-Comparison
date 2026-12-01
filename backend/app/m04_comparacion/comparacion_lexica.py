"""M-04, fase 1: comparación semántico-léxica de nombres de relaciones.

Implementa SL = JW(N(nombre_A), N(nombre_B)). Las evidencias semánticas
externas no se infieren: se registran separadamente si fueron proporcionadas.
"""

from __future__ import annotations

import re
import unicodedata
from itertools import product
from typing import Any, Mapping

import networkx as nx


# La tesis indica tratar singular/plural, pero no fija un lematizador.
# Solo se aplican reglas conservadoras; no se modifica el nombre original.
def normalizar_nombre(nombre: str) -> str:
    """Normaliza mayúsculas, diacríticos, separadores y plurales sencillos."""
    if not isinstance(nombre, str):
        raise TypeError("El nombre debe ser una cadena de texto.")
    texto = unicodedata.normalize("NFKD", nombre.casefold())
    texto = "".join(c for c in texto if not unicodedata.combining(c))
    texto = re.sub(r"[_\-\s]+", " ", texto).strip()
    # Regla intencionalmente limitada: evitar eliminar una 's' semántica.
    palabras = []
    for palabra in texto.split():
        if len(palabra) >= 5 and palabra.endswith("es") and palabra[-3] in "dlnr":
            palabra = palabra[:-2]  # ej.: trabajadores -> trabajador
        elif len(palabra) >= 5 and palabra.endswith("s") and palabra[-2] in "aeiou":
            palabra = palabra[:-1]  # ej.: alumnos -> alumno
        palabras.append(palabra)
    return " ".join(palabras)


def similitud_jaro(cadena_a: str, cadena_b: str) -> float:
    """Implementación determinista de Jaro, sin dependencias adicionales."""
    if cadena_a == cadena_b:
        return 1.0
    if not cadena_a or not cadena_b:
        return 0.0
    distancia = max(len(cadena_a), len(cadena_b)) // 2 - 1
    marcas_a = [False] * len(cadena_a)
    marcas_b = [False] * len(cadena_b)
    coincidencias = 0
    for i, caracter in enumerate(cadena_a):
        inicio = max(0, i - distancia)
        fin = min(len(cadena_b), i + distancia + 1)
        for j in range(inicio, fin):
            if not marcas_b[j] and caracter == cadena_b[j]:
                marcas_a[i] = marcas_b[j] = True
                coincidencias += 1
                break
    if not coincidencias:
        return 0.0
    transposiciones = 0
    j = 0
    for i, marcado in enumerate(marcas_a):
        if marcado:
            while not marcas_b[j]:
                j += 1
            if cadena_a[i] != cadena_b[j]:
                transposiciones += 1
            j += 1
    m = coincidencias
    return (m / len(cadena_a) + m / len(cadena_b) + (m - transposiciones / 2) / m) / 3


def similitud_jaro_winkler(cadena_a: str, cadena_b: str) -> float:
    """Jaro-Winkler estándar: prefijo máximo de 4 y factor 0.1."""
    jaro = similitud_jaro(cadena_a, cadena_b)
    if jaro <= 0.7:
        return jaro
    prefijo = 0
    for a, b in zip(cadena_a[:4], cadena_b[:4]):
        if a != b:
            break
        prefijo += 1
    return jaro + prefijo * 0.1 * (1 - jaro)


def _relaciones(grafo: nx.MultiDiGraph) -> list[tuple[str, str]]:
    if not isinstance(grafo, nx.MultiDiGraph):
        raise TypeError("Se espera nx.MultiDiGraph en ambas entradas.")
    return [
        (identificador, datos["nombre"])
        for identificador, datos in grafo.nodes(data=True)
        if datos.get("tipo") == "relacion"
    ]


def comparar_nombres_relaciones(
    grafo_a: nx.MultiDiGraph,
    grafo_b: nx.MultiDiGraph,
    evidencias_semanticas: Mapping[tuple[str, str], Mapping[str, Any]] | None = None,
    consultar_semantica: bool = False,
) -> list[dict]:
    """Compara todas las parejas de relaciones de A y B.

    `evidencias_semanticas` es opcional y debe provenir de una fuente real:
      {(id_a, id_b): {"tipo": "equivalencia" | "relacion_semantica",
                      "fuente": "...", "detalle": "..."}}
    Sin evidencia externa Psem es None, no 0.
    Si consultar_semantica=True, solicita evidencias al adaptador semántico genérico.
    No decide correspondencias candidatas (eso pertenece a la fase 3).
    """
    relaciones_a = _relaciones(grafo_a)
    relaciones_b = _relaciones(grafo_b)
    if consultar_semantica and evidencias_semanticas is not None:
        raise ValueError(
            "Utiliza consultar_semantica=True o evidencias_semanticas, no ambos."
        )
    if consultar_semantica:
        from app.m04_comparacion.evidencia_semantica import (
            recuperar_evidencias_semanticas,
        )

        evidencias_semanticas = recuperar_evidencias_semanticas(grafo_a, grafo_b)
    evidencias_semanticas = evidencias_semanticas or {}
    resultados = []

    for (id_a, nombre_a), (id_b, nombre_b) in product(relaciones_a, relaciones_b):
        normal_a = normalizar_nombre(nombre_a)
        normal_b = normalizar_nombre(nombre_b)
        evidencia = evidencias_semanticas.get((id_a, id_b))
        p_sem = None
        if evidencia is not None:
            tipo = evidencia.get("tipo")
            fuente = evidencia.get("fuente")
            if tipo not in ("equivalencia", "relacion_semantica"):
                raise ValueError(f"Tipo de evidencia semántica no reconocido: {tipo!r}")
            if not isinstance(fuente, str) or not fuente.strip():
                raise ValueError("La evidencia semántica debe indicar su fuente.")
            p_sem = 1.0 if tipo == "equivalencia" else 0.5

        resultados.append(
            {
                "elemento_a": id_a,
                "elemento_b": id_b,
                "componente": "REL",
                "nombre_a": nombre_a,
                "nombre_b": nombre_b,
                "nombre_normalizado_a": normal_a,
                "nombre_normalizado_b": normal_b,
                "similitud_lexica": similitud_jaro_winkler(normal_a, normal_b),
                "evidencia_semantica": (
                    dict(evidencia) if evidencia is not None else None
                ),
                "puntuacion_semantica": p_sem,
            }
        )
    return resultados


if __name__ == "__main__":
    from pathlib import Path
    from app.m02_extraccion.interpretador_esquema import interpretar_esquema
    from app.m03_modelado.constructor_grafo import construir_grafo

    raiz_backend = Path(__file__).resolve().parents[2]

    # Cambia solamente estos dos nombres para comparar otros PDF.
    archivo_a = "EjemploEsquema.pdf"
    archivo_b = "EjemploEsquema2.pdf"

    ruta_a = raiz_backend / "tests" / archivo_a
    ruta_b = raiz_backend / "tests" / archivo_b
    for ruta in (ruta_a, ruta_b):
        if not ruta.is_file():
            raise FileNotFoundError(f"No se encontró el archivo: {ruta}")

    grafo_a = construir_grafo(interpretar_esquema(ruta_a))
    grafo_b = construir_grafo(interpretar_esquema(ruta_b))
    resultados = comparar_nombres_relaciones(grafo_a, grafo_b, consultar_semantica=True)

    print("\n--- COMPARACIÓN SEMÁNTICO-LÉXICA ---")
    print("Esquema A:", archivo_a)
    print("Esquema B:", archivo_b)
    print("\n--- RESULTADOS POR PAREJA ---")
    for r in resultados:
        e = r["evidencia_semantica"]
        tipo = e.get("relacion", e["tipo"]) if e else "sin evidencia"
        print(
            f"{r['nombre_a']} ↔ {r['nombre_b']} | "
            f"SL: {r['similitud_lexica']:.4f} | "
            f"Psem: {r['puntuacion_semantica']} | Evidencia: {tipo}"
        )
        if e:
            print("  Fuente:", e["fuente"])
            print("  Detalle:", e.get("detalle", e.get("synsets", e.get("conexiones"))))
    print("\nTotal de parejas comparadas:", len(resultados))
