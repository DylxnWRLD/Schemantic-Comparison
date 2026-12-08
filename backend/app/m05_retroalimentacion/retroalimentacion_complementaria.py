"""M-05: retroalimentación complementaria para SC e inciertas.

No reclasifica ni altera los resultados originales de M-04.
"""

import re

MARCADORES = re.compile(r"\{([A-Za-z_][A-Za-z_0-9]*)\}")


def nombre_visible(identificador):
    if not isinstance(identificador, str):
        return ""

    texto = identificador.split(":", 1)[-1]

    return texto or identificador


def completar(plantilla, variables):
    texto = plantilla.get("texto")

    if not isinstance(texto, str):
        return None

    requeridas = set(plantilla.get("variables") or []) | set(MARCADORES.findall(texto))

    if not all(
        isinstance(variables.get(k), str) and variables[k].strip() for k in requeridas
    ):
        return None

    return MARCADORES.sub(lambda m: variables[m.group(1)], texto)


def describir_evidencia_incierta(evidencias):
    """Describe las evidencias disponibles sin inferir equivalencia."""

    if not isinstance(evidencias, dict):
        return None

    partes = []

    for clave, frase in (
        ("Plex", "una medida de semejanza léxica"),
        ("Psem", "una medida de semejanza semántica"),
        ("Pest", "una medida de semejanza estructural"),
    ):
        valor = evidencias.get(clave)

        if isinstance(valor, (int, float)) and not isinstance(valor, bool):
            partes.append(f"{frase} registrada (puntuación {valor:g})")

    if evidencias.get("tipo") == "equivalencia":
        partes.append("evidencia léxica registrada de posible equivalencia")

    return "; ".join(partes) if partes else None


def generar_retroalimentacion_complementaria(resultado, catalogo):
    """Genera explicaciones SC, GEN-03 y GEN-01."""

    explicaciones = []
    pendientes = []

    tax = resultado.get("clasificaciones_taxonomia") or {}

    # ==========================================================
    # 1. RETROALIMENTACIÓN ESPECÍFICA PARA SC
    # ==========================================================

    clasificados_sc = set()

    for hallazgo in tax.get("sin_correspondencia", []):

        codigo = hallazgo.get("codigo")
        evidencia = hallazgo.get("evidencia") or {}
        lado = evidencia.get("esquema")
        elemento = hallazgo.get("elemento_a")

        if lado not in ("A", "B") or not isinstance(elemento, str):
            pendientes.append(
                {
                    "codigo": codigo,
                    "motivo": "lado o elemento SC ausente",
                }
            )
            continue

        clasificados_sc.add((lado, elemento))

        plantilla = (catalogo.get(codigo) or [None])[0]

        if not plantilla:
            pendientes.append(
                {
                    "codigo": codigo,
                    "motivo": "sin plantilla SC",
                }
            )
            continue

        nombre = nombre_visible(elemento)

        relacion, punto, atributo = nombre.partition(".")

        variables = {
            "esquema": lado,
            "relacion": relacion,
        }

        if punto:
            variables["atributo"] = atributo

        if codigo == "SC-01":
            variables["relacion"] = nombre

        texto = completar(plantilla, variables)

        if not texto:
            pendientes.append(
                {
                    "codigo": codigo,
                    "elemento": elemento,
                    "motivo": "variables SC insuficientes",
                }
            )
            continue

        explicaciones.append(
            {
                "codigo": codigo,
                "identificador": plantilla["identificador"],
                "elemento_a": elemento if lado == "A" else None,
                "elemento_b": elemento if lado == "B" else None,
                "texto": texto,
                "limitacion": (
                    hallazgo.get("limitacion_catalogo") or plantilla.get("precaucion")
                ),
                "evidencia": evidencia,
                "estado_seleccion": "asociada_por_clasificacion",
            }
        )

    # ==========================================================
    # 2. RETROALIMENTACIÓN GENERAL PARA SC: GEN-03
    # ==========================================================

    plantilla_sc_general = (catalogo.get("GEN-03") or [None])[0]

    sc = resultado.get("SC") or {}

    for lado, campo in (
        ("A", "sin_correspondencia_consolidada_a"),
        ("B", "sin_correspondencia_consolidada_b"),
    ):

        for elemento in sc.get(campo, []):

            # No generar GEN-03 si existe una
            # clasificación taxonómica específica.
            if (lado, elemento) in clasificados_sc:
                continue

            variables = {
                "elemento": nombre_visible(elemento),
                "esquema": lado,
            }

            texto = (
                completar(plantilla_sc_general, variables)
                if plantilla_sc_general
                else None
            )

            if not texto:
                pendientes.append(
                    {
                        "codigo": "GEN-03",
                        "elemento": elemento,
                        "esquema": lado,
                        "motivo": "Plantilla GEN-03 no disponible o incompleta",
                    }
                )
                continue

            explicaciones.append(
                {
                    "codigo": "GEN-03",
                    "identificador": plantilla_sc_general["identificador"],
                    "elemento_a": elemento if lado == "A" else None,
                    "elemento_b": elemento if lado == "B" else None,
                    "texto": texto,
                    "limitacion": plantilla_sc_general.get("precaucion"),
                    "evidencia": {
                        "esquema": lado,
                        "estado": "sin_correspondencia_consolidada",
                    },
                    "estado_seleccion": "asociada_por_resultado_general",
                }
            )

    # ==========================================================
    # 3. RETROALIMENTACIÓN PARA INCIERTAS: GEN-01
    # ==========================================================

    plantilla_gen = (catalogo.get("GEN-01") or [None])[0]

    for componente in ("relaciones", "atributos"):

        for hallazgo in (resultado.get("I_comp") or {}).get(componente, []):

            a = hallazgo.get("elemento_a")
            b = hallazgo.get("elemento_b")

            if not isinstance(a, str) or not isinstance(b, str):
                continue

            evidencia = hallazgo.get("evidencias") or {}

            detalle = describir_evidencia_incierta(evidencia)

            limitacion = (
                "la evidencia disponible no permitió " "consolidar esta asociación"
            )

            variables = {
                "elemento_A": nombre_visible(a),
                "elemento_B": nombre_visible(b),
                "evidencias": (
                    detalle or "su registro como alternativa candidata en M-04"
                ),
                "limitacion": limitacion,
            }

            texto = completar(plantilla_gen, variables) if plantilla_gen else None

            if not texto:
                pendientes.append(
                    {
                        "codigo": "GEN-01",
                        "elemento_a": a,
                        "elemento_b": b,
                        "motivo": "plantilla GEN-01 incompleta",
                    }
                )
                continue

            explicaciones.append(
                {
                    "codigo": "GEN-01",
                    "identificador": plantilla_gen["identificador"],
                    "elemento_a": a,
                    "elemento_b": b,
                    "texto": texto,
                    "limitacion": (
                        "La incertidumbre no equivale " "a ausencia de correspondencia."
                    ),
                    "evidencia": evidencia,
                    "estado_seleccion": "alternativa_no_consolidada",
                }
            )

    return {
        "explicaciones": explicaciones,
        "pendientes": pendientes,
    }
