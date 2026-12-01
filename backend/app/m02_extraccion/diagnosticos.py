"""Diagnósticos observables de extracción e interpretación de esquemas.

DIAG-07 se reserva para M-03, al construir el grafo.
"""

NIVELES = {
    "DIAG-01": "advertencia",
    "DIAG-02": "advertencia",
    "DIAG-03": "advertencia",
    "DIAG-04": "advertencia",
    "DIAG-05": "advertencia",
    "DIAG-06": "advertencia",
    "DIAG-07": "advertencia",
}


def crear_diagnostico(codigo: str, alcance: dict, descripcion: str) -> dict:
    """Construye d_p = (Codigo, Nivel, Alcance, Desc) de forma serializable."""
    if codigo not in NIVELES:
        raise ValueError(f"Código de diagnóstico desconocido: {codigo}")
    return {
        "codigo": codigo,
        "nivel": NIVELES[codigo],
        "alcance": alcance,
        "descripcion": descripcion,
    }


def generar_diagnosticos(relaciones: list[dict], validacion: dict) -> list[dict]:
    """Genera DIAG-01 a DIAG-06 basados exclusivamente en evidencias de M-02."""
    diagnosticos = []

    for relacion in relaciones:
        if not relacion.get("llave_primaria"):
            diagnosticos.append(
                crear_diagnostico(
                    "DIAG-01",
                    {
                        "componente": "REL",
                        "pagina": relacion["pagina"],
                        "relacion": relacion["nombre"],
                    },
                    "No se identificó ningún atributo marcado como llave primaria en la relación.",
                )
            )

    for atributo in validacion.get("fk_sin_referencia", []):
        diagnosticos.append(
            crear_diagnostico(
                "DIAG-02",
                {
                    "componente": "ATR-FK",
                    "pagina": atributo["pagina"],
                    "relacion": atributo["relacion"],
                    "atributo": atributo["atributo"],
                },
                "El atributo presenta un indicio tipográfico de llave foránea (cursiva), pero no se identificó una dependencia referencial completa que confirme su participación.",
            )
        )

    for referencia in validacion.get("referencias", []):
        alcance = {
            "componente": "REF",
            "pagina": referencia["pagina"],
            "dibujo": referencia["dibujo"],
            "relacion_origen": referencia["relacion_origen"],
            "atributo_origen": referencia["atributo_origen"],
            "relacion_destino": referencia["relacion_destino"],
            "atributo_destino": referencia["atributo_destino"],
        }

        if not referencia["conexion_completa"]:
            estados = (
                referencia.get("estado_atributo_origen"),
                referencia.get("estado_atributo_destino"),
            )
            if "ambiguo" in estados:
                # El detector ya proporciona las alternativas geométricas
                # del extremo ambiguo. Conservarlas en el alcance permite
                # presentarlas también en M-05 sin volver a analizar el PDF.
                partes = []
                if estados[0] == "ambiguo":
                    candidatos = list(referencia.get("candidatos_origen", []))
                    alcance["candidatos_origen"] = candidatos
                    partes.append(
                        "Origen ("
                        + str(referencia.get("relacion_origen") or "sin relación")
                        + "): "
                        + (
                            ", ".join(candidatos)
                            if candidatos
                            else "sin candidatos registrados"
                        )
                    )
                if estados[1] == "ambiguo":
                    candidatos = list(referencia.get("candidatos_destino", []))
                    alcance["candidatos_destino"] = candidatos
                    partes.append(
                        "Destino ("
                        + str(referencia.get("relacion_destino") or "sin relación")
                        + "): "
                        + (
                            ", ".join(candidatos)
                            if candidatos
                            else "sin candidatos registrados"
                        )
                    )
                diagnosticos.append(
                    crear_diagnostico(
                        "DIAG-04",
                        alcance,
                        "La conexión presenta una asociación geométrica ambigua. "
                        + "; ".join(partes)
                        + ".",
                    )
                )
            else:
                diagnosticos.append(
                    crear_diagnostico(
                        "DIAG-03",
                        alcance,
                        "No fue posible identificar completamente los extremos de la referencia geométrica.",
                    )
                )
            continue

        if not referencia["cursiva_origen"]:
            diagnosticos.append(
                crear_diagnostico(
                    "DIAG-05",
                    alcance,
                    "La dependencia referencial está confirmada por la conexión geométrica, pero el atributo de origen no presenta la marca tipográfica de llave foránea (cursiva).",
                )
            )
        if not referencia["pk_destino"]:
            diagnosticos.append(
                crear_diagnostico(
                    "DIAG-06",
                    alcance,
                    "El atributo de destino de la referencia no presenta la marca de llave primaria (subrayado).",
                )
            )

    return diagnosticos
