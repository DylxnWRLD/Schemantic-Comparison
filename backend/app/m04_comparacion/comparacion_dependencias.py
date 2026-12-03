"""M-04, fase 5: contraste exploratorio de REF y FUN entre dos grafos.

No decide correspondencias definitivas ni declara errores de diseño.
Recibe las alternativas de relaciones y atributos de las fases 3 y 4.
La compatibilidad referencial exige candidatas tanto para relaciones como
para sus atributos de origen y destino; informa evidencia parcial por separado.
"""

from __future__ import annotations

from itertools import product
from pathlib import Path
import networkx as nx


def _validar_grafo(grafo):
    if not isinstance(grafo, nx.MultiDiGraph):
        raise TypeError("Se esperaba un nx.MultiDiGraph de M-03.")


def _referencias(grafo: nx.MultiDiGraph) -> list[dict]:
    """Extrae exclusivamente aristas referenciales; omite pertenencia."""
    referencias = []
    for origen, destino, clave, datos in grafo.edges(keys=True, data=True):
        if datos.get("tipo") != "dependencia_referencial":
            continue
        atributos = (grafo.nodes[origen], grafo.nodes[destino])
        if any(d.get("tipo") != "atributo" for d in atributos):
            raise ValueError("Una referencia debe conectar dos atributos.")
        referencias.append(
            {
                "id": f"{origen}->{destino}#{clave}",
                "atributo_origen": origen,
                "atributo_destino": destino,
                "relacion_origen": atributos[0]["relacion"],
                "relacion_destino": atributos[1]["relacion"],
                "nombre_origen": atributos[0]["nombre"],
                "nombre_destino": atributos[1]["nombre"],
                "evidencia": datos.get("evidencia", {}).copy(),
            }
        )
    return referencias


def _dependencias_funcionales(grafo: nx.MultiDiGraph) -> list[dict]:
    """Usa F_obs de M-03; no infiere dependencias funcionales adicionales."""
    resultado = []
    for df in grafo.graph.get("dependencias_funcionales_observables", []):
        rel = df["relacion"]
        if rel not in grafo or grafo.nodes[rel].get("tipo") != "relacion":
            raise ValueError(f"Dependencia funcional con relación inexistente: {rel}")
        resultado.append(
            {
                "relacion": rel,
                "nombre_relacion": grafo.nodes[rel]["nombre"],
                "determinante": list(df["determinante"]),
                "determinado": list(df["determinado"]),
                "fundamento": df.get("fundamento", "llave_primaria"),
            }
        )
    return resultado


def _indice_candidatas(candidatas: list[dict]) -> dict[tuple[str, str], list[dict]]:
    indice = {}
    for candidata in candidatas:
        par = (candidata["elemento_a"], candidata["elemento_b"])
        indice.setdefault(par, []).append(candidata)
    return indice


def _detalle_candidata(indice: dict, par: tuple[str, str]) -> dict:
    """Evidencia trazable: la presencia de una candidata no implica equivalencia."""
    registros = indice.get(par, [])
    evidencias = []
    for registro in registros:
        e = registro.get("evidencias") or {}
        evidencias.append(
            {
                "razones_seleccion": sorted(set(registro.get("razones_seleccion", []))),
                "similitud_lexica": e.get("similitud_lexica"),
                "puntuacion_semantica": e.get("puntuacion_semantica"),
                "evidencia_semantica": e.get("evidencia_semantica"),
                "coincidencias_estructurales": e.get("coincidencias_estructurales"),
                "cantidad_coincidencias_estructurales": e.get(
                    "cantidad_coincidencias_estructurales"
                ),
                "indicadores_coincidentes": e.get("indicadores_coincidentes"),
            }
        )
    return {
        "existe": bool(registros),
        "razones": sorted(
            {r for registro in registros for r in registro.get("razones_seleccion", [])}
        ),
        "evidencias": evidencias,
        "tiene_apoyo_semantico": any(
            e["puntuacion_semantica"] is not None for e in evidencias
        ),
    }


def _cobertura_con_candidatas(
    grupo_a: list[str], grupo_b: list[str], indice: dict
) -> dict:
    """Indica cobertura por lado; nunca equivale a una asignación 1:1."""
    parejas = [
        {
            "atributo_a": a,
            "atributo_b": b,
            "razones": _detalle_candidata(indice, (a, b))["razones"],
        }
        for a, b in product(grupo_a, grupo_b)
        if (a, b) in indice
    ]
    cubiertos_a = {p["atributo_a"] for p in parejas}
    cubiertos_b = {p["atributo_b"] for p in parejas}
    return {
        "parejas_candidatas": parejas,
        "atributos_a_con_candidata": sorted(cubiertos_a),
        "atributos_b_con_candidata": sorted(cubiertos_b),
        "atributos_a_sin_candidata": sorted(set(grupo_a) - cubiertos_a),
        "atributos_b_sin_candidata": sorted(set(grupo_b) - cubiertos_b),
        "cobertura_a": len(cubiertos_a) == len(grupo_a),
        "cobertura_b": len(cubiertos_b) == len(grupo_b),
        "cobertura_bilateral": len(cubiertos_a) == len(grupo_a)
        and len(cubiertos_b) == len(grupo_b),
        "asignacion_univoca_confirmada": False,
    }


def comparar_dependencias(
    grafo_a: nx.MultiDiGraph,
    grafo_b: nx.MultiDiGraph,
    candidatas_relaciones: list[dict],
    candidatas_atributos: list[dict],
) -> dict:
    """Contrasta REF y FUN sin imponer correspondencias ni umbrales.

    REF registra candidaturas en cuatro extremos, evidencia semántica de
    las relaciones de destino y alternativas que compiten por una referencia.
    FUN distingue cantidad de determinantes, cobertura interna y reubicaciones
    candidatas de atributos entre la llave primaria y el conjunto determinado.
    """
    _validar_grafo(grafo_a)
    _validar_grafo(grafo_b)
    indice_rel = _indice_candidatas(candidatas_relaciones)
    indice_atr = _indice_candidatas(candidatas_atributos)
    ref_a, ref_b = _referencias(grafo_a), _referencias(grafo_b)
    fun_a, fun_b = _dependencias_funcionales(grafo_a), _dependencias_funcionales(
        grafo_b
    )

    pares_ref = []
    for a, b in product(ref_a, ref_b):
        comprobaciones = {
            "relacion_origen": _detalle_candidata(
                indice_rel, (a["relacion_origen"], b["relacion_origen"])
            ),
            "relacion_destino": _detalle_candidata(
                indice_rel, (a["relacion_destino"], b["relacion_destino"])
            ),
            "atributo_origen": _detalle_candidata(
                indice_atr, (a["atributo_origen"], b["atributo_origen"])
            ),
            "atributo_destino": _detalle_candidata(
                indice_atr, (a["atributo_destino"], b["atributo_destino"])
            ),
        }
        numero = sum(prueba["existe"] for prueba in comprobaciones.values())
        estado = (
            "apoyo_referencial_completo"
            if numero == 4
            else "apoyo_referencial_parcial" if numero else "sin_apoyo_de_candidatas"
        )
        pares_ref.append(
            {
                "componente": "REF",
                "referencia_a": a,
                "referencia_b": b,
                "estado": estado,
                "comprobaciones": comprobaciones,
                "cantidad_apoyos": numero,
                "total_comprobaciones": 4,
                "evidencia_contextual": {
                    "anclaje_semantico_relacion_origen": comprobaciones[
                        "relacion_origen"
                    ]["tiene_apoyo_semantico"],
                    "anclaje_semantico_relacion_destino": comprobaciones[
                        "relacion_destino"
                    ]["tiene_apoyo_semantico"],
                    "anclaje_semantico_atributo_origen": comprobaciones[
                        "atributo_origen"
                    ]["tiene_apoyo_semantico"],
                    "anclaje_semantico_atributo_destino": comprobaciones[
                        "atributo_destino"
                    ]["tiene_apoyo_semantico"],
                    "alternativas_para_referencia_a": [],
                    "alternativas_para_referencia_b": [],
                    "competencia_por_otros_destinos": False,
                    "estado": "por_evaluar",
                },
                "advertencia": "Apoyo provisional; no confirma equivalencia referencial ni coherencia global.",
            }
        )

    # Las alternativas se obtienen sobre los apoyos COMPLETOS: la existencia
    # de múltiples opciones no determina cuál es semánticamente correcta.
    completos = [p for p in pares_ref if p["cantidad_apoyos"] == 4]
    for par in pares_ref:
        a_id = par["referencia_a"]["id"]
        b_id = par["referencia_b"]["id"]
        alternas_a = [
            p["referencia_b"]["id"]
            for p in completos
            if p["referencia_a"]["id"] == a_id
        ]
        alternas_b = [
            p["referencia_a"]["id"]
            for p in completos
            if p["referencia_b"]["id"] == b_id
        ]
        contexto = par["evidencia_contextual"]
        contexto["alternativas_para_referencia_a"] = sorted(set(alternas_a))
        contexto["alternativas_para_referencia_b"] = sorted(set(alternas_b))
        contexto["competencia_por_otros_destinos"] = (
            len(set(alternas_a)) > 1 or len(set(alternas_b)) > 1
        )
        if par["cantidad_apoyos"] < 4:
            contexto["estado"] = "apoyo_incompleto"
        elif contexto["anclaje_semantico_relacion_destino"]:
            contexto["estado"] = "apoyo_candidato_con_anclaje_semantico"
        elif contexto["competencia_por_otros_destinos"]:
            contexto["estado"] = "apoyo_candidato_ambiguo"
        else:
            contexto["estado"] = "apoyo_candidato_sin_anclaje_semantico"

    referencias_sin_apoyo_a = [
        r
        for r in ref_a
        if not any(p["referencia_a"]["id"] == r["id"] for p in completos)
    ]
    referencias_sin_apoyo_b = [
        r
        for r in ref_b
        if not any(p["referencia_b"]["id"] == r["id"] for p in completos)
    ]

    por_rel_a = {d["relacion"]: d for d in fun_a}
    por_rel_b = {d["relacion"]: d for d in fun_b}
    pares_fun = []
    for candidata in candidatas_relaciones:
        ra, rb = candidata["elemento_a"], candidata["elemento_b"]
        a, b = por_rel_a.get(ra), por_rel_b.get(rb)
        if a is None or b is None:
            pares_fun.append(
                {
                    "componente": "FUN",
                    "relacion_a": ra,
                    "relacion_b": rb,
                    "estado": "sin_evidencia_funcional_en_un_esquema",
                    "dependencia_a": a,
                    "dependencia_b": b,
                    "nota": "Ausencia de F_obs derivable, no inexistencia de dependencias reales.",
                }
            )
            continue

        pk_a = [f"{ra}.{nombre}" for nombre in a["determinante"]]
        pk_b = [f"{rb}.{nombre}" for nombre in b["determinante"]]
        nl_a = [f"{ra}.{nombre}" for nombre in a["determinado"]]
        nl_b = [f"{rb}.{nombre}" for nombre in b["determinado"]]
        dentro_determinantes = _cobertura_con_candidatas(pk_a, pk_b, indice_atr)
        dentro_determinados = _cobertura_con_candidatas(nl_a, nl_b, indice_atr)
        # Una llave en A puede resultar candidata a un atributo determinado
        # por otra llave en B: evidenciar reorganización, NO equivalencia.
        llave_a_a_determinado_b = _cobertura_con_candidatas(pk_a, nl_b, indice_atr)
        determinado_a_a_llave_b = _cobertura_con_candidatas(nl_a, pk_b, indice_atr)
        diferencias = {
            "cantidad_determinantes": len(pk_a) != len(pk_b),
            "cantidad_determinados": len(nl_a) != len(nl_b),
            "cobertura_determinantes_no_bilateral": not dentro_determinantes[
                "cobertura_bilateral"
            ],
            "cobertura_determinados_no_bilateral": not dentro_determinados[
                "cobertura_bilateral"
            ],
            "reubicacion_candidata_de_funcion": bool(
                llave_a_a_determinado_b["parejas_candidatas"]
                or determinado_a_a_llave_b["parejas_candidatas"]
            ),
        }
        pares_fun.append(
            {
                "componente": "FUN",
                "relacion_a": ra,
                "relacion_b": rb,
                "nombre_relacion_a": a["nombre_relacion"],
                "nombre_relacion_b": b["nombre_relacion"],
                "dependencia_a": a,
                "dependencia_b": b,
                "cantidad_atributos_llave_a": len(pk_a),
                "cantidad_atributos_llave_b": len(pk_b),
                "diferencia_composicion_llave": diferencias["cantidad_determinantes"],
                "cantidad_determinados_a": len(nl_a),
                "cantidad_determinados_b": len(nl_b),
                "diferencia_cantidad_determinados": diferencias[
                    "cantidad_determinados"
                ],
                "candidatas_determinantes": dentro_determinantes,
                "candidatas_determinados": dentro_determinados,
                "candidatas_llave_a_a_determinados_b": llave_a_a_determinado_b,
                "candidatas_determinados_a_a_llave_b": determinado_a_a_llave_b,
                "diferencias_observables": diferencias,
                "estado": "evidencia_funcional_comparada",
                "advertencia": "Las candidatas no son asignaciones 1:1; diferencias de estructura no prueban errores.",
            }
        )

    return {
        "fase": 5,
        "referencias": {
            "observadas_a": ref_a,
            "observadas_b": ref_b,
            "parejas_evaluadas": pares_ref,
            "sin_apoyo_completo_a": referencias_sin_apoyo_a,
            "sin_apoyo_completo_b": referencias_sin_apoyo_b,
        },
        "funcionales": {
            "observadas_a": fun_a,
            "observadas_b": fun_b,
            "parejas_evaluadas": pares_fun,
        },
        "estado": "evidencias_provisionales_para_consolidacion",
    }


if __name__ == "__main__":
    from app.m02_extraccion.interpretador_esquema import interpretar_esquema
    from app.m03_modelado.constructor_grafo import construir_grafo
    from app.m04_comparacion.correspondencias_candidatas import (
        generar_correspondencias_candidatas,
    )
    from app.m04_comparacion.correspondencias_candidatas_atributos import (
        generar_correspondencias_candidatas_atributos,
    )

    raiz = Path(__file__).resolve().parents[2]
    # Cambia únicamente estos dos nombres de archivos PDF en backend/tests/.
    archivo_a = "comparacion_esquema1.pdf"
    archivo_b = "comparacion_esquema2.pdf"
    rutas = [raiz / "tests" / n for n in (archivo_a, archivo_b)]
    for ruta in rutas:
        if not ruta.is_file():
            raise FileNotFoundError(f"No se encontró el PDF: {ruta}")

    ga, gb = (construir_grafo(interpretar_esquema(r)) for r in rutas)
    cr = generar_correspondencias_candidatas(ga, gb, consultar_semantica=True)
    ca = generar_correspondencias_candidatas_atributos(
        ga, gb, cr, consultar_semantica=True
    )
    resultado = comparar_dependencias(ga, gb, cr, ca)

    print("\n--- FASE 5: COMPARACIÓN DE DEPENDENCIAS ---")
    print("Esquema A:", archivo_a, "| Esquema B:", archivo_b)
    print("Relaciones candidatas:", len(cr), "| Atributos candidatos:", len(ca))
    refs = resultado["referencias"]
    print(
        "\nREFERENCIAS:",
        len(refs["observadas_a"]),
        "en A,",
        len(refs["observadas_b"]),
        "en B",
    )
    print("Pares REF evaluados:", len(refs["parejas_evaluadas"]))
    for par in refs["parejas_evaluadas"]:
        a, b = par["referencia_a"], par["referencia_b"]
        print(
            f"  A: {a['atributo_origen']} → {a['atributo_destino']}\n"
            f"  B: {b['atributo_origen']} → {b['atributo_destino']}\n"
            f"  Apoyos: {par['cantidad_apoyos']}/4 | {par['estado']}\n"
            f"  Contexto: {par['evidencia_contextual']['estado']} | "
            f"otras opciones A={len(par['evidencia_contextual']['alternativas_para_referencia_a'])}, "
            f"B={len(par['evidencia_contextual']['alternativas_para_referencia_b'])}"
        )
    print("\nDEPENDENCIAS FUNCIONALES OBSERVABLES:")
    for par in resultado["funcionales"]["parejas_evaluadas"]:
        a, b = par["dependencia_a"], par["dependencia_b"]
        if a is None or b is None:
            print(f"  {par['relacion_a']} ↔ {par['relacion_b']}: {par['estado']}")
            continue
        print(
            f"  {par['nombre_relacion_a']} ↔ {par['nombre_relacion_b']} | "
            f"llave {len(a['determinante'])} vs {len(b['determinante'])} | "
            f"determinados {len(a['determinado'])} vs {len(b['determinado'])} | "
            f"diferencia llave={par['diferencia_composicion_llave']}"
        )
        print(
            f"    Cobertura candidatas determinantes A/B: "
            f"{par['candidatas_determinantes']['cobertura_a']}/"
            f"{par['candidatas_determinantes']['cobertura_b']} | "
            f"determinados A/B: "
            f"{par['candidatas_determinados']['cobertura_a']}/"
            f"{par['candidatas_determinados']['cobertura_b']}"
        )
        print(
            f"    Posibles cambios de función: "
            f"llave A → determinado B={len(par['candidatas_llave_a_a_determinados_b']['parejas_candidatas'])}, "
            f"determinado A → llave B={len(par['candidatas_determinados_a_a_llave_b']['parejas_candidatas'])}"
        )
    print(
        "\nTodo lo mostrado es EVIDENCIA para la fase 6; no confirma correspondencias ni errores."
    )
