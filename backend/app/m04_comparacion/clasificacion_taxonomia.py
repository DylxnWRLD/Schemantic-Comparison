"""M-04: asociación de hallazgos con la taxonomía del capítulo 3.

No modifica la consolidación, no selecciona plantillas de M-05 y no
confirma equivalencias. Los criterios aún no evaluables quedan pendientes.
El catálogo JSON es copia literal de las filas del Excel proporcionado.
"""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

CATALOGO = Path(__file__).with_name("taxonomia_hallazgos.json")


def leer_taxonomia(ruta=CATALOGO):
    with Path(ruta).open("r", encoding="utf-8") as archivo:
        contenido = json.load(archivo)
    catalogos = contenido["hojas"]
    for categoria in ("correspondencias", "divergencias", "sin_correspondencia"):
        if not catalogos.get(categoria):
            raise ValueError(f"La taxonomía no contiene {categoria}.")
    return catalogos


def normalizar(nombre):
    """Normalización ortográfica limitada, sin inferir sinonimia."""
    nombre = unicodedata.normalize("NFKC", str(nombre)).casefold()
    return re.sub(r"[\s_-]+", "", nombre)


def registrar(
    destino,
    catalogo,
    codigo,
    tipo,
    a=None,
    b=None,
    evidencia=None,
    estado="evidencia_observable",
):
    fila = catalogo.get(codigo)
    if fila is None:
        raise KeyError(f"Código no presente en el Excel: {codigo}")
    destino.append(
        {
            "codigo": codigo,
            "clasificacion": fila.get("Tipo", fila.get("Diagnóstico", "")),
            "componente": fila.get("Componente", ""),
            "elemento_a": a,
            "elemento_b": b,
            "estado": estado,
            "evidencia": evidencia or {},
            "limitacion_catalogo": fila.get(
                "Alcance / limitación", fila.get("Limitación", "")
            ),
        }
    )


def atributos_relacion(g, rel):
    return [
        a
        for a in g.successors(rel)
        if g.nodes[a].get("tipo") == "atributo"
        and any(e.get("tipo") == "pertenencia" for e in g[rel][a].values())
    ]


def referencias_relacion(g, rel, orientacion):
    """Cuenta referencias entre atributos, no aristas de pertenencia."""
    total = 0
    for origen, destino, datos in g.edges(data=True):
        if datos.get("tipo") != "dependencia_referencial":
            continue
        atributo = origen if orientacion == "salientes" else destino
        if g.nodes[atributo].get("relacion") == rel:
            total += 1
    return total


def clasificar_resultados(
    resultado,
    grafo_a,
    grafo_b,
    candidatas_relaciones=(),
    candidatas_atributos=(),
    catalogo_ruta=CATALOGO,
):
    """Adjunta `clasificaciones_taxonomia` a R_comp sin alterar C_cons/D_cons/SC/I_comp.

    Solo asigna un código cuando sus condiciones pueden verificarse con la
    información disponible. 'Pendiente' significa que no se ha probado la
    condición, NO que sea falsa. La taxonomía no convierte una candidata en
    correspondencia confirmada.
    """
    catalogos = leer_taxonomia(catalogo_ruta)
    corr = {r["Código"]: r for r in catalogos["correspondencias"]}
    div = {r["Código"]: r for r in catalogos["divergencias"]}
    sc = {r["Código"]: r for r in catalogos["sin_correspondencia"]}
    rels = resultado.get("C_cons", {}).get("relaciones", [])
    atrs = resultado.get("C_cons", {}).get("atributos", [])
    refs = resultado.get("C_cons", {}).get("referencias", [])
    corpus = {
        "correspondencias": [],
        "divergencias": [],
        "sin_correspondencia": [],
        "diagnosticos": [],
        "sin_clasificar": [],
        "pendientes": [],
    }
    entregados = set()

    def reg(
        grupo,
        mapa,
        codigo,
        tipo,
        a=None,
        b=None,
        evidencia=None,
        estado="evidencia_observable",
    ):
        marca = (grupo, codigo, a, b)
        if marca in entregados:
            return
        entregados.add(marca)
        registrar(corpus[grupo], mapa, codigo, tipo, a, b, evidencia, estado)

    # CORR: los códigos denotan tipos de evidencia y NO validan equivalencias.
    for r in rels:
        a, b = r["elemento_a"], r["elemento_b"]
        na, nb = grafo_a.nodes[a]["nombre"], grafo_b.nodes[b]["nombre"]
        ev = r.get("evidencias", {})
        if normalizar(na) == normalizar(nb):
            reg(
                "correspondencias",
                corr,
                "CORR-01",
                "REL",
                a,
                b,
                {"nombres": (na, nb)},
                "asociacion_condicional",
            )
        if (
            normalizar(na) != normalizar(nb)
            and ev.get("puntuacion_semantica") is not None
        ):
            reg(
                "correspondencias",
                corr,
                "CORR-02",
                "REL",
                a,
                b,
                {
                    "Psem": ev["puntuacion_semantica"],
                    "evidencia": ev.get("evidencia_semantica"),
                },
                "evidencia_semantica_candidata",
            )
        # CORR-03: solamente si los cinco indicadores originales coinciden totalmente.
        ia, ib = ev.get("indicadores_a"), ev.get("indicadores_b")
        if isinstance(ia, dict) and isinstance(ib, dict) and ia and ia == ib:
            reg(
                "correspondencias",
                corr,
                "CORR-03",
                "REL",
                a,
                b,
                {"indicadores_a": ia, "indicadores_b": ib},
                "evidencia_estructural_candidata",
            )
        if na != nb:
            reg(
                "divergencias",
                div,
                "DIV-01",
                "REL",
                a,
                b,
                {"nombre_a": na, "nombre_b": nb},
            )
        ats_a, ats_b = atributos_relacion(grafo_a, a), atributos_relacion(grafo_b, b)
        if len(ats_a) != len(ats_b):
            reg(
                "divergencias",
                div,
                "DIV-04",
                "REL",
                a,
                b,
                {"cantidad_a": len(ats_a), "cantidad_b": len(ats_b)},
            )
        pk_a, pk_b = grafo_a.nodes[a].get("llave_primaria", []), grafo_b.nodes[b].get(
            "llave_primaria", []
        )
        if len(pk_a) != len(pk_b):
            reg(
                "divergencias",
                div,
                "DIV-06",
                "ATR-PK",
                a,
                b,
                {"pk_a": pk_a, "pk_b": pk_b},
            )
        for orientacion in ("salientes", "entrantes"):
            x, y = referencias_relacion(grafo_a, a, orientacion), referencias_relacion(
                grafo_b, b, orientacion
            )
            if x != y:
                reg(
                    "divergencias",
                    div,
                    "DIV-09",
                    "REF",
                    a,
                    b,
                    {
                        "orientacion": orientacion,
                        "referencias_a": x,
                        "referencias_b": y,
                    },
                )

    for r in atrs:
        a, b = r["elemento_a"], r["elemento_b"]
        na, nb = grafo_a.nodes[a]["nombre"], grafo_b.nodes[b]["nombre"]
        da, db = grafo_a.nodes[a], grafo_b.nodes[b]
        if normalizar(na) == normalizar(nb):
            reg(
                "correspondencias",
                corr,
                "CORR-04",
                "ATR",
                a,
                b,
                {"nombres": (na, nb)},
                "asociacion_condicional",
            )
        if (
            normalizar(na) != normalizar(nb)
            and r.get("evidencias", {}).get("puntuacion_semantica") is not None
        ):
            reg(
                "correspondencias",
                corr,
                "CORR-05",
                "ATR",
                a,
                b,
                {"Psem": r["evidencias"]["puntuacion_semantica"]},
                "evidencia_semantica_candidata",
            )
        roles_a = (bool(da.get("es_pk")), bool(da.get("es_fk")))
        roles_b = (bool(db.get("es_pk")), bool(db.get("es_fk")))
        if roles_a == roles_b and any(roles_a):
            reg(
                "correspondencias",
                corr,
                "CORR-06",
                "ATR",
                a,
                b,
                {
                    "PK_A": roles_a[0],
                    "FK_A": roles_a[1],
                    "PK_B": roles_b[0],
                    "FK_B": roles_b[1],
                },
                "evidencia_estructural_candidata",
            )
        if na != nb:
            reg(
                "divergencias",
                div,
                "DIV-02",
                "ATR",
                a,
                b,
                {"nombre_a": na, "nombre_b": nb},
            )
        if (roles_a[0] and roles_a[1]) != (roles_b[0] and roles_b[1]):
            reg(
                "divergencias",
                div,
                "DIV-08",
                "ATR",
                a,
                b,
                {"roles_a": roles_a, "roles_b": roles_b},
            )

    # REF conservada por la fase 6: la dirección ya fue verificada allí.
    for r in refs:
        reg(
            "correspondencias",
            corr,
            "CORR-07",
            "REF",
            r.get("elemento_a"),
            r.get("elemento_b"),
            {
                "criterio_previo": r.get("criterio"),
                "extremo_destino_asociado": r.get(
                    "atributo_destino_con_correspondencia"
                ),
            },
            "referencia_condicional",
        )
        if r.get("atributo_destino_con_correspondencia") is False:
            reg(
                "divergencias",
                div,
                "DIV-11",
                "REF",
                r.get("elemento_a"),
                r.get("elemento_b"),
                {
                    "destino_a": r.get("atributo_destino_a"),
                    "destino_b": r.get("atributo_destino_b"),
                    "nota": "Diferencia de asociación de extremos, no error ni ausencia de equivalencia",
                },
            )

    # FUN: patrones observables, no inferir dependencias parciales ni transitivas.
    fase5 = resultado.get("E_comp", {}).get("dependencias_fase5", {})
    consolidadas = {(r["elemento_a"], r["elemento_b"]) for r in rels}
    for p in fase5.get("funcionales", {}).get("parejas_evaluadas", []):
        a, b = p["relacion_a"], p["relacion_b"]
        if (a, b) not in consolidadas:
            continue
        npa, npb = p.get("cantidad_atributos_llave_a"), p.get(
            "cantidad_atributos_llave_b"
        )
        nda, ndb = p.get("cantidad_determinados_a"), p.get("cantidad_determinados_b")
        if npa == npb and nda == ndb and npa is not None and nda is not None:
            reg(
                "correspondencias",
                corr,
                "CORR-08",
                "FUN",
                a,
                b,
                {
                    "cant_determinantes_a": npa,
                    "cant_determinantes_b": npb,
                    "cant_determinados_a": nda,
                    "cant_determinados_b": ndb,
                },
                "semejanza_de_patron_candidata",
            )
        if npa != npb:
            reg(
                "divergencias",
                div,
                "DIV-14",
                "FUN",
                a,
                b,
                {"determinantes_a": npa, "determinantes_b": npb},
            )
        if nda != ndb:
            reg(
                "divergencias",
                div,
                "DIV-15",
                "FUN",
                a,
                b,
                {"determinados_a": nda, "determinados_b": ndb},
            )

    # Comparación global de cardinalidad de REL: no significa omisión.
    total_a = sum(d.get("tipo") == "relacion" for _, d in grafo_a.nodes(data=True))
    total_b = sum(d.get("tipo") == "relacion" for _, d in grafo_b.nodes(data=True))
    if total_a != total_b:
        reg(
            "divergencias",
            div,
            "DIV-03",
            "REL",
            None,
            None,
            {"total_a": total_a, "total_b": total_b},
        )

    # SC solo cuando el elemento no tiene ni una sola candidata.
    # Elementos con candidatas no consolidadas pertenecen a I_comp, no a SC.
    ca_rel = {(c["elemento_a"], c["elemento_b"]) for c in candidatas_relaciones}
    ca_atr = {(c["elemento_a"], c["elemento_b"]) for c in candidatas_atributos}
    for lado, g in (("A", grafo_a), ("B", grafo_b)):
        for nodo, d in g.nodes(data=True):
            if d.get("tipo") not in ("relacion", "atributo"):
                continue
            opciones = ca_rel if d["tipo"] == "relacion" else ca_atr
            if any(nodo == (p[0] if lado == "A" else p[1]) for p in opciones):
                continue
            if d["tipo"] == "relacion":
                codigo = "SC-01"
            elif d.get("es_pk"):
                codigo = "SC-02"
            elif d.get("es_fk"):
                codigo = "SC-03"
            else:
                codigo = "SC-04"
            reg(
                "sin_correspondencia",
                sc,
                codigo,
                d.get("tipo"),
                nodo,
                None,
                {"esquema": lado, "criterio": "ninguna_candidata_identificada"},
                "sin_candidata_observable_no_equivalencia_descartada",
            )

    # Diagnósticos ya asignados por M-02/M-03: se conservan sin reinterpretar.
    cat_diag = {r["Código"]: r for r in catalogos["diagnosticos"]}
    for lado, registros in (
        ("A", resultado.get("D_A", [])),
        ("B", resultado.get("D_B", [])),
    ):
        for diagnostico in registros:
            codigo = diagnostico.get("codigo")
            if codigo in cat_diag:
                corpus["diagnosticos"].append(
                    {
                        "codigo": codigo,
                        "esquema": lado,
                        "diagnostico": diagnostico,
                        "descripcion_catalogo": cat_diag[codigo].get("Diagnóstico", ""),
                        "estado": "diagnostico_original_conservado",
                    }
                )
            else:
                corpus["sin_clasificar"].append(
                    {
                        "origen": "diagnostico",
                        "motivo": "código no encontrado en el catálogo",
                        "registro": diagnostico,
                    }
                )

    # Un hallazgo anterior sin traducción directa NO se descarta.
    traducciones = {
        "diferencia_cantidad_atributos": {"DIV-04"},
        "diferencia_composicion_llave_primaria": {"DIV-06"},
        "cambio_atributo_referenciado": {"DIV-11"},
        "diferencia_participacion_llave": {"DIV-08"},
        "diferencia_dependencia_funcional_observable": {"DIV-14", "DIV-15"},
    }
    for anterior in resultado.get("D_cons", []):
        a, b = anterior.get("elemento_a"), anterior.get("elemento_b")
        presentes = {
            r["codigo"]
            for r in corpus["divergencias"]
            if r["elemento_a"] == a and r["elemento_b"] == b
        }
        if not (traducciones.get(anterior.get("tipo"), set()) & presentes):
            corpus["sin_clasificar"].append(
                {
                    "origen": "D_cons",
                    "registro": anterior,
                    "motivo": "La evidencia disponible no basta para aplicar una condición del Excel.",
                }
            )

    # Se mantienen sin clasificar las operaciones que no puede verificar
    # el registro disponible, sin simular DIV-05/10/12/13 y SC-05/06.
    codigos_usados = {
        r["codigo"]
        for grupo in ("correspondencias", "divergencias", "sin_correspondencia")
        for r in corpus[grupo]
    }
    pendientes = {
        "DIV-05": "Requiere verificar distribución de atributos entre relaciones asociadas.",
        "DIV-07": "Requiere resolver correspondencia de componentes de PK, no comparar solo nombres.",
        "DIV-10": "Requiere comparar formalmente la dirección entre pares de relaciones equivalentes.",
        "DIV-12": "Requiere verificar ruta intermedia frente a referencia directa.",
        "DIV-13": "Requiere comparar patrones de vecindad/rutas y su interpretación.",
        "SC-05": "Requiere determinar si una REF realmente carece de correspondencia, no solo de consolidación.",
        "SC-06": "Requiere determinar si una FUN realmente carece de correspondencia.",
    }
    for codigo, razon in pendientes.items():
        corpus["pendientes"].append(
            {"codigo": codigo, "motivo": razon, "estado": "regla_no_implementada"}
        )
    corpus["fuente_taxonomia"] = Path(catalogo_ruta).name
    corpus["advertencia"] = (
        "Clasificaciones de evidencia; las correspondencias siguen siendo condicionales."
    )
    salida = {**resultado, "clasificaciones_taxonomia": corpus}
    return salida
