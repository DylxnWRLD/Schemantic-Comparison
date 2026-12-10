"""M-05: Recepción y preparación de resultados."""


def preparar_resultados(resultados_comparacion: dict) -> dict:
    """
    Prepara la salida de M-04 para seleccionar plantillas.

    Conserva las clasificaciones, sus evidencias y
    los resultados originales sin modificarlos.
    """
    if not isinstance(resultados_comparacion, dict):
        raise TypeError("Los resultados de M-04 deben ser un diccionario.")

    campos_requeridos = (
        "C_cons",
        "D_cons",
        "SC",
        "I_comp",
        "E_comp",
        "D_A",
        "D_B",
        "SimG",
        "clasificaciones_taxonomia",
    )

    faltantes = [
        campo for campo in campos_requeridos if campo not in resultados_comparacion
    ]

    if faltantes:
        raise ValueError(f"Faltan campos de M-04: {', '.join(faltantes)}")

    taxonomia = resultados_comparacion["clasificaciones_taxonomia"]

    if not isinstance(taxonomia, dict):
        raise TypeError("Las clasificaciones deben ser un diccionario.")

    grupos = (
        "correspondencias",
        "divergencias",
        "sin_correspondencia",
    )

    pares_fun = {
        (p["relacion_a"], p["relacion_b"]): p
        for p in resultados_comparacion.get("E_comp", {})
        .get("dependencias_fase5", {})
        .get("funcionales", {})
        .get("parejas_evaluadas", [])
        if p.get("estado") == "evidencia_funcional_comparada"
    }

    preparados = []

    for grupo in grupos:
        registros = taxonomia.get(grupo, [])

        if not isinstance(registros, list):
            raise TypeError(f"El grupo {grupo} debe ser una lista.")

        for registro in registros:
            evidencia = dict(registro.get("evidencia") or {})

            if registro["codigo"] in {
                "CORR-08", "DIV-14", "DIV-15"
            }:
                par = pares_fun.get(
                    (
                        registro.get("elemento_a"),
                        registro.get("elemento_b"),
                    )
                )

                if par:
                    evidencia.update(
                        dependencia_a=par["dependencia_a"],
                        dependencia_b=par["dependencia_b"],
                    )

            preparados.append(
                {
                    "categoria": grupo,
                    "codigo": registro["codigo"],
                    "clasificacion": registro["clasificacion"],
                    "componente": registro["componente"],
                    "elemento_a": registro.get("elemento_a"),
                    "elemento_b": registro.get("elemento_b"),
                    "estado": registro.get("estado"),
                    "evidencia": evidencia,
                    "limitacion": registro.get("limitacion_catalogo"),
                }
            )

    return {
        "hallazgos_preparados": preparados,
        "resultados_originales": resultados_comparacion,
    }

# Main para pruebas rápidas
if __name__ == "__main__":
    resultado = {
        "C_cons": [],
        "D_cons": [],
        "SC": [],
        "I_comp": [],
        "E_comp": {},
        "D_A": [],
        "D_B": [],
        "SimG": None,
        "clasificaciones_taxonomia": {
            "correspondencias": [
                {
                    "codigo": "CORR-01",
                    "clasificacion": "Relaciones con coincidencia nominal",
                    "componente": "REL",
                    "elemento_a": "ESTUDIANTE",
                    "elemento_b": "ESTUDIANTE",
                    "estado": "evidencia_observable",
                    "evidencia": {},
                }
            ],
            "divergencias": [],
            "sin_correspondencia": [],
        },
    }

    preparados = preparar_resultados(resultado)

    print("=== PRUEBA M-05: FASE 1 ===")
    print("Clasificaciones preparadas:", len(preparados["hallazgos_preparados"]))

    for hallazgo in preparados["hallazgos_preparados"]:
        print("Código:", hallazgo["codigo"])
        print("Clasificación:", hallazgo["clasificacion"])
        print("Componente:", hallazgo["componente"])
        print("Elemento A:", hallazgo["elemento_a"])
        print("Elemento B:", hallazgo["elemento_b"])
        print("Evidencia:", hallazgo["evidencia"])
