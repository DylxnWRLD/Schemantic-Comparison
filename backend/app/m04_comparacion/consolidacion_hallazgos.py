"""M-04, fase 6: consolidación de hallazgos.

Idea del procedimiento:
  1. Buscar asociaciones consistentes entre RELACIONES.
  2. Asociar ATRIBUTOS dentro de esas relaciones.
  3. Asociar REFERENCIAS que preservan su función.
  4. Describir DIVERGENCIAS observables.
  5. Separar alternativas y elementos no consolidados.

IMPORTANTE: consolidar significa seleccionar una hipótesis sustentada por
las reglas del prototipo; no demuestra equivalencia ni errores de diseño.
"""

from __future__ import annotations

from collections import defaultdict
from pathlib import Path
import networkx as nx

from app.m04_comparacion.clasificacion_taxonomia import clasificar_resultados

LIMITE_ASIGNACIONES = 50000  # protección de ejecución, NO umbral semántico


def nodos_de_tipo(grafo, tipo):
    return sorted(n for n, datos in grafo.nodes(data=True) if datos.get("tipo") == tipo)


def indice_candidatas(candidatas):
    return {(c["elemento_a"], c["elemento_b"]): c for c in candidatas}


def referencias_del_grafo(grafo):
    """Cada referencia se expresa como (rel_origen, rel_destino, atributo_origen, atributo_destino)."""
    return sorted(
        {
            (grafo.nodes[a]["relacion"], grafo.nodes[b]["relacion"], a, b)
            for a, b, datos in grafo.edges(data=True)
            if datos.get("tipo") == "dependencia_referencial"
        }
    )


def atributos_de(grafo, relacion):
    return sorted(
        a
        for a in grafo.successors(relacion)
        if grafo.nodes[a].get("tipo") == "atributo"
        and any(d.get("tipo") == "pertenencia" for d in grafo[relacion][a].values())
    )


def consolidar_relaciones(grafo_a, grafo_b, candidatas):
    """Busca asignaciones uno-a-uno y conserva solo parejas invariables.

    La comparación de asignaciones tiene prioridades explícitas:
    (1) más parejas, (2) más anclajes Psem=1, (3) más referencias
    conservadas. NO se suman indicadores de naturaleza diferente.
    """
    indice = indice_candidatas(candidatas)
    relaciones_a = nodos_de_tipo(grafo_a, "relacion")
    opciones = {a: sorted(b for aa, b in indice if aa == a) for a in relaciones_a}
    arcos_a = {(a, b) for a, b, _, _ in referencias_del_grafo(grafo_a)}
    arcos_b = {(a, b) for a, b, _, _ in referencias_del_grafo(grafo_b)}
    orden = sorted(relaciones_a, key=lambda a: (len(opciones[a]), a))
    mejor = None
    soluciones = []
    cantidad = 0
    truncada = False

    def evaluar(asignacion):
        anclajes = sum(
            indice[a, b].get("evidencias", {}).get("puntuacion_semantica") == 1.0
            for a, b in asignacion.items()
        )
        referencias = sum(
            (asignacion[a], asignacion[b]) in arcos_b
            for a, b in arcos_a
            if a in asignacion and b in asignacion
        )
        return len(asignacion), anclajes, referencias

    def explorar(posicion, asignacion, usados_b):
        nonlocal mejor, soluciones, cantidad, truncada
        if truncada:
            return
        if posicion == len(orden):
            cantidad += 1
            if cantidad > LIMITE_ASIGNACIONES:
                truncada = True
                return
            valor = evaluar(asignacion)
            if mejor is None or valor > mejor:
                mejor, soluciones = valor, [asignacion.copy()]
            elif valor == mejor:
                soluciones.append(asignacion.copy())
            return

        a = orden[posicion]
        explorar(posicion + 1, asignacion, usados_b)  # A sin pareja
        for b in opciones[a]:
            if b not in usados_b:
                asignacion[a] = b
                explorar(posicion + 1, asignacion, usados_b | {b})
                del asignacion[a]

    explorar(0, {}, set())
    busqueda = {
        "estado": "busqueda_no_exhaustiva" if truncada else "busqueda_completa",
        "soluciones": [] if truncada else soluciones,
        "objetivo": None if truncada else mejor,
        "asignaciones_exploradas": cantidad,
        "advertencia": (
            "Límite de búsqueda alcanzado; no se consolidan relaciones."
            if truncada
            else "Resultados condicionados por las candidatas y prioridades declaradas."
        ),
    }
    if truncada or not soluciones:
        return {}, busqueda

    # Una pareja se consolida solamente si está en TODAS las mejores soluciones.
    fijas = {
        a: b
        for a, b in soluciones[0].items()
        if all(solucion.get(a) == b for solucion in soluciones)
    }
    return fijas, busqueda


def apoyo_referencial_atributos(grafo_a, grafo_b, relaciones_fijas):
    """Asocia extremos de referencias cuando sus relaciones están alineadas."""
    apoyos = defaultdict(list)
    for ra, da, origen_a, destino_a in referencias_del_grafo(grafo_a):
        for rb, db, origen_b, destino_b in referencias_del_grafo(grafo_b):
            if relaciones_fijas.get(ra) != rb or relaciones_fijas.get(da) != db:
                continue
            evidencia = {
                "referencia_origen_a": origen_a,
                "referencia_origen_b": origen_b,
                "referencia_destino_a": destino_a,
                "referencia_destino_b": destino_b,
            }
            apoyos[origen_a, origen_b].append(evidencia)
            apoyos[destino_a, destino_b].append(evidencia)
    return apoyos


def consolidar_atributos(grafo_a, grafo_b, relaciones_fijas, candidatas):
    """Tres rondas: semántica, función referencial y léxico recíproco.

    En cada ronda solo acepta pares sin competidores en esa ronda.
    Esto evita decidir arbitrariamente entre empates.
    """
    candidatos = indice_candidatas(candidatas)
    apoyos = apoyo_referencial_atributos(grafo_a, grafo_b, relaciones_fijas)
    fijos, justificaciones = {}, {}

    for relacion_a, relacion_b in sorted(relaciones_fijas.items()):
        pares = {
            (a, b): c
            for (a, b), c in candidatos.items()
            if c.get("relacion_a") == relacion_a and c.get("relacion_b") == relacion_b
        }
        libres_a = set(atributos_de(grafo_a, relacion_a))
        libres_b = set(atributos_de(grafo_b, relacion_b))

        for criterio in (
            "anclaje_semantico",
            "coherencia_referencial",
            "maximo_lexico_reciproco",
        ):
            propuestos = {}
            for (a, b), candidata in pares.items():
                if a not in libres_a or b not in libres_b:
                    continue
                evidencias = candidata.get("evidencias", {})
                if criterio == "anclaje_semantico":
                    valido = evidencias.get("puntuacion_semantica") == 1.0
                elif criterio == "coherencia_referencial":
                    valido = bool(apoyos.get((a, b)))
                else:
                    sl = evidencias.get("similitud_lexica")
                    valores_a = [
                        c.get("evidencias", {}).get("similitud_lexica")
                        for (aa, bb), c in pares.items()
                        if aa == a and bb in libres_b
                    ]
                    valores_b = [
                        c.get("evidencias", {}).get("similitud_lexica")
                        for (aa, bb), c in pares.items()
                        if bb == b and aa in libres_a
                    ]
                    valores_a = [v for v in valores_a if v is not None]
                    valores_b = [v for v in valores_b if v is not None]
                    valido = (
                        sl is not None
                        and valores_a
                        and valores_b
                        and (sl == max(valores_a) == max(valores_b))
                    )
                if valido:
                    propuestos[a, b] = candidata

            # Solo pares sin competencia en los dos sentidos.
            for (a, b), candidata in sorted(propuestos.items()):
                if a not in libres_a or b not in libres_b:
                    continue
                if sum(x == a for x, _ in propuestos) != 1:
                    continue
                if sum(y == b for _, y in propuestos) != 1:
                    continue
                fijos[a] = b
                libres_a.remove(a)
                libres_b.remove(b)
                justificaciones[a, b] = {
                    "criterio": criterio,
                    "candidata": candidata,
                    "referencias": apoyos.get((a, b), []),
                }

    pendientes = [
        c
        for (a, b), c in candidatos.items()
        if a not in fijos and b not in fijos.values()
    ]
    return fijos, justificaciones, pendientes


def tipo_atributo(datos):
    pk, fk = datos.get("es_pk", False), datos.get("es_fk", False)
    return (
        "ATR-PK/FK" if pk and fk else "ATR-PK" if pk else "ATR-FK" if fk else "ATR-NL"
    )


def consolidar_referencias(evidencias_fase5, relaciones_fijas, atributos_fijos):
    """Conserva función referencial; un identificador destino puede variar."""
    resultado = []
    for a in evidencias_fase5["referencias"]["observadas_a"]:
        for b in evidencias_fase5["referencias"]["observadas_b"]:
            if relaciones_fijas.get(a["relacion_origen"]) != b["relacion_origen"]:
                continue
            if relaciones_fijas.get(a["relacion_destino"]) != b["relacion_destino"]:
                continue
            if atributos_fijos.get(a["atributo_origen"]) != b["atributo_origen"]:
                continue
            coincide_destino = (
                atributos_fijos.get(a["atributo_destino"]) == b["atributo_destino"]
            )
            resultado.append(
                {
                    "componente": "REF",
                    "elemento_a": a["id"],
                    "elemento_b": b["id"],
                    "estado": "funcion_referencial_conservada_condicional",
                    "criterio": "relaciones_y_atributo_origen_asociados",
                    "atributo_destino_con_correspondencia": coincide_destino,
                    "atributo_destino_a": a["atributo_destino"],
                    "atributo_destino_b": b["atributo_destino"],
                    "advertencia": "Función referencial conservada, no identidad de identificadores.",
                }
            )
    return resultado


def identificar_divergencias(ga, gb, relaciones, atributos, referencias, fase5):
    """Registra diferencias observables sin convertirlas en errores."""
    diferencias = []

    def agregar(componente, tipo, a, b, evidencia):
        diferencias.append(
            {
                "componente": componente,
                "tipo": tipo,
                "elemento_a": a,
                "elemento_b": b,
                "evidencia": evidencia,
                "interpretacion": "diferencia_estructural_no_error",
            }
        )

    for relacion in relaciones:
        a, b = relacion["elemento_a"], relacion["elemento_b"]
        pk_a, pk_b = ga.nodes[a].get("llave_primaria", []), gb.nodes[b].get(
            "llave_primaria", []
        )
        if len(pk_a) != len(pk_b):
            agregar(
                "ATR-PK",
                "diferencia_composicion_llave_primaria",
                a,
                b,
                {
                    "cantidad_a": len(pk_a),
                    "cantidad_b": len(pk_b),
                    "llave_a": pk_a,
                    "llave_b": pk_b,
                },
            )
        n_a, n_b = len(atributos_de(ga, a)), len(atributos_de(gb, b))
        if n_a != n_b:
            agregar(
                "REL",
                "diferencia_cantidad_atributos",
                a,
                b,
                {"cantidad_a": n_a, "cantidad_b": n_b},
            )

    for referencia in referencias:
        if not referencia["atributo_destino_con_correspondencia"]:
            agregar(
                "REF",
                "cambio_atributo_referenciado",
                referencia["elemento_a"],
                referencia["elemento_b"],
                {
                    "atributo_destino_a": referencia["atributo_destino_a"],
                    "atributo_destino_b": referencia["atributo_destino_b"],
                },
            )

    for atributo in atributos:
        a, b = atributo["elemento_a"], atributo["elemento_b"]
        for campo, componente in (("es_pk", "ATR-PK"), ("es_fk", "ATR-FK")):
            valor_a, valor_b = bool(ga.nodes[a].get(campo)), bool(
                gb.nodes[b].get(campo)
            )
            if valor_a != valor_b:
                agregar(
                    componente,
                    "diferencia_participacion_llave",
                    a,
                    b,
                    {"rol": campo, "valor_a": valor_a, "valor_b": valor_b},
                )

    pares_rel = {(r["elemento_a"], r["elemento_b"]) for r in relaciones}
    for funcional in fase5["funcionales"]["parejas_evaluadas"]:
        a, b = funcional["relacion_a"], funcional["relacion_b"]
        if (a, b) not in pares_rel or funcional.get(
            "estado"
        ) != "evidencia_funcional_comparada":
            continue
        if funcional.get("diferencia_composicion_llave") or funcional.get(
            "diferencia_cantidad_determinados"
        ):
            agregar(
                "FUN",
                "diferencia_dependencia_funcional_observable",
                a,
                b,
                {
                    "dependencia_a": funcional["dependencia_a"],
                    "dependencia_b": funcional["dependencia_b"],
                },
            )
    return diferencias


def identificar_sin_correspondencia(ga, gb, rel_fijas, atr_fijos):
    todos_a = set(nodos_de_tipo(ga, "relacion") + nodos_de_tipo(ga, "atributo"))
    todos_b = set(nodos_de_tipo(gb, "relacion") + nodos_de_tipo(gb, "atributo"))
    usados_a = set(rel_fijas) | set(atr_fijos)
    usados_b = set(rel_fijas.values()) | set(atr_fijos.values())
    return {
        "sin_correspondencia_consolidada_a": sorted(todos_a - usados_a),
        "sin_correspondencia_consolidada_b": sorted(todos_b - usados_b),
        "nota": "Incluye elementos inciertos; NO demuestra ausencia de equivalencia.",
    }


def identificar_inciertas(
    candidatas_rel, candidatas_atr, rel_fijas, atr_fijos, pendientes_atr, busqueda
):
    def alternativas(candidatas, fijas, componente):
        return [
            {
                "componente": componente,
                "elemento_a": c["elemento_a"],
                "elemento_b": c["elemento_b"],
                "estado": "alternativa_no_consolidada",
                "evidencias": c.get("evidencias", {}),
            }
            for c in candidatas
            if fijas.get(c["elemento_a"]) != c["elemento_b"]
        ]

    return {
        "relaciones": alternativas(candidatas_rel, rel_fijas, "REL"),
        "atributos": alternativas(candidatas_atr, atr_fijos, "ATR"),
        "atributos_pendientes_en_relaciones_consolidadas": [
            {"elemento_a": c["elemento_a"], "elemento_b": c["elemento_b"]}
            for c in pendientes_atr
        ],
        "busqueda_relaciones": busqueda,
    }


def consolidar_hallazgos(
    grafo_a: nx.MultiDiGraph,
    grafo_b: nx.MultiDiGraph,
    candidatas_relaciones: list[dict],
    candidatas_atributos: list[dict],
    evidencias_dependencias: dict,
) -> dict:
    """Coordina las operaciones y devuelve R_comp compatible con las fases 7/8."""
    if not isinstance(grafo_a, nx.MultiDiGraph) or not isinstance(
        grafo_b, nx.MultiDiGraph
    ):
        raise TypeError("Ambos esquemas deben ser nx.MultiDiGraph.")
    if (
        not isinstance(evidencias_dependencias, dict)
        or evidencias_dependencias.get("fase") != 5
    ):
        raise ValueError("Se requieren evidencias de la fase 5.")

    rel_fijas, busqueda = consolidar_relaciones(grafo_a, grafo_b, candidatas_relaciones)
    atr_fijos, motivos, pendientes = consolidar_atributos(
        grafo_a, grafo_b, rel_fijas, candidatas_atributos
    )

    indice_rel = indice_candidatas(candidatas_relaciones)
    relaciones = []
    for a, b in sorted(rel_fijas.items()):
        candidata = indice_rel[a, b]
        relaciones.append(
            {
                "componente": "REL",
                "elemento_a": a,
                "elemento_b": b,
                "nombre_a": candidata.get("nombre_a"),
                "nombre_b": candidata.get("nombre_b"),
                "estado": "consolidada_condicional",
                "criterio": "asociacion_invariante_entre_soluciones_optimas",
                "evidencias": candidata.get("evidencias", {}),
            }
        )

    atributos = []
    for a, b in sorted(atr_fijos.items()):
        evidencia = motivos[a, b]
        criterio = evidencia["criterio"]
        atributos.append(
            {
                "componente": "ATR",
                "elemento_a": a,
                "elemento_b": b,
                "nombre_a": grafo_a.nodes[a]["nombre"],
                "nombre_b": grafo_b.nodes[b]["nombre"],
                "componente_a": tipo_atributo(grafo_a.nodes[a]),
                "componente_b": tipo_atributo(grafo_b.nodes[b]),
                "estado": "consolidada_condicional",
                "alcance_correspondencia": {
                    "coherencia_referencial": "funcion_referencial_candidata",
                    "anclaje_semantico": "semejanza_semantica_respaldada",
                    "maximo_lexico_reciproco": "semejanza_lexica_contextual",
                }[criterio],
                "criterio": criterio,
                "evidencias": evidencia["candidata"].get("evidencias", {}),
                "evidencias_referenciales": evidencia["referencias"],
            }
        )

    referencias = consolidar_referencias(evidencias_dependencias, rel_fijas, atr_fijos)
    resultado = {
        "fase": 6,
        "C_cons": {
            "relaciones": relaciones,
            "atributos": atributos,
            "referencias": referencias,
        },
        "D_cons": identificar_divergencias(
            grafo_a,
            grafo_b,
            relaciones,
            atributos,
            referencias,
            evidencias_dependencias,
        ),
        "SC": identificar_sin_correspondencia(grafo_a, grafo_b, rel_fijas, atr_fijos),
        "I_comp": identificar_inciertas(
            candidatas_relaciones,
            candidatas_atributos,
            rel_fijas,
            atr_fijos,
            pendientes,
            busqueda,
        ),
        "E_comp": {
            "candidatas_relaciones": len(candidatas_relaciones),
            "candidatas_atributos": len(candidatas_atributos),
            "dependencias_fase5": evidencias_dependencias,
        },
        "D_A": list(grafo_a.graph.get("diagnosticos", [])),
        "D_B": list(grafo_b.graph.get("diagnosticos", [])),
        "SimG": None,
        "estado": "consolidacion_condicional_exploratoria",
        "advertencia": (
            "La consolidación depende de las candidatas, la extracción y las reglas; "
            "no prueba equivalencia semántica ni errores."
        ),
    }
    # Asociación posterior con códigos del Excel; no altera la consolidación.
    return clasificar_resultados(
        resultado, grafo_a, grafo_b, candidatas_relaciones, candidatas_atributos
    )


# Se conserva la entrada anterior para cualquier módulo que ya la importe.
consolidar_y_clasificar = consolidar_hallazgos


if __name__ == "__main__":
    from app.m02_extraccion.interpretador_esquema import interpretar_esquema
    from app.m03_modelado.constructor_grafo import construir_grafo
    from app.m04_comparacion.correspondencias_candidatas import (
        generar_correspondencias_candidatas,
    )
    from app.m04_comparacion.correspondencias_candidatas_atributos import (
        generar_correspondencias_candidatas_atributos,
    )
    from app.m04_comparacion.comparacion_dependencias import comparar_dependencias

    raiz = Path(__file__).resolve().parents[2]
    archivo_a = "comparacion_esquema1.pdf"  # Cambia solo estos nombres.
    archivo_b = "comparacion_esquema2.pdf"
    rutas = [raiz / "tests" / nombre for nombre in (archivo_a, archivo_b)]
    for ruta in rutas:
        if not ruta.is_file():
            raise FileNotFoundError(ruta)

    ga, gb = [construir_grafo(interpretar_esquema(ruta)) for ruta in rutas]
    candidatas_rel = generar_correspondencias_candidatas(
        ga, gb, consultar_semantica=True
    )
    candidatas_atr = generar_correspondencias_candidatas_atributos(
        ga, gb, candidatas_rel, consultar_semantica=True
    )
    dependencias = comparar_dependencias(ga, gb, candidatas_rel, candidatas_atr)
    resultado = consolidar_hallazgos(
        ga, gb, candidatas_rel, candidatas_atr, dependencias
    )

    print("\n--- FASE 6: CONSOLIDACIÓN DE HALLAZGOS ---")
    print("Esquema A:", archivo_a, "| Esquema B:", archivo_b)
    print("Candidatas REL:", len(candidatas_rel), "| ATR:", len(candidatas_atr))
    busqueda = resultado["I_comp"]["busqueda_relaciones"]
    print("Asignaciones evaluadas:", busqueda["asignaciones_exploradas"])
    print("Objetivo (parejas, anclajes, referencias):", busqueda["objetivo"])
    print("Soluciones óptimas:", len(busqueda["soluciones"]))
    for categoria, registros in resultado["C_cons"].items():
        print(f"\n{categoria.upper()} ({len(registros)}):")
        for registro in registros:
            print(
                " ",
                registro["elemento_a"],
                "↔",
                registro["elemento_b"],
                "|",
                registro["criterio"],
            )
    print("\nDIVERGENCIAS:", len(resultado["D_cons"]))
    for registro in resultado["D_cons"]:
        print(
            " ",
            registro["componente"],
            registro["tipo"],
            registro["elemento_a"],
            "↔",
            registro["elemento_b"],
        )
    print("\nSIN CORRESPONDENCIA CONSOLIDADA:", resultado["SC"])
    print(
        "ALTERNATIVAS NO CONSOLIDADAS: REL=",
        len(resultado["I_comp"]["relaciones"]),
        "ATR=",
        len(resultado["I_comp"]["atributos"]),
    )
    clasificaciones = resultado["clasificaciones_taxonomia"]
    print("\n--- CLASIFICACIONES DE LA TAXONOMÍA ---")
    for grupo in ("correspondencias", "divergencias", "sin_correspondencia"):
        registros = clasificaciones[grupo]
        print(grupo.upper(), len(registros))
        for r in registros:
            print(" ", r["codigo"], r["elemento_a"], "↔", r["elemento_b"])
    print(
        "Códigos cuya evaluación sigue pendiente:",
        ", ".join(r["codigo"] for r in clasificaciones["pendientes"]),
    )
    print("SimG pendiente de fase 7.")
