"""M-05. Fase 3.3.1: Recepción y preparación de resultados."""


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

    preparados = []

    for grupo in grupos:
        registros = taxonomia.get(grupo, [])

        if not isinstance(registros, list):
            raise TypeError(f"El grupo {grupo} debe ser una lista.")

        for registro in registros:
            preparados.append(
                {
                    "categoria": grupo,
                    "codigo": registro["codigo"],
                    "clasificacion": registro["clasificacion"],
                    "componente": registro["componente"],
                    "elemento_a": registro.get("elemento_a"),
                    "elemento_b": registro.get("elemento_b"),
                    "estado": registro.get("estado"),
                    "evidencia": registro.get("evidencia", {}),
                    "limitacion": registro.get("limitacion_catalogo"),
                }
            )

    return {
        "hallazgos_preparados": preparados,
        "resultados_originales": resultados_comparacion,
    }


if __name__ == "__main__":
    import json
    from pathlib import Path

    ruta = Path("resultado_m04.json")

    if not ruta.exists():
        print(f"No se encontró el archivo: {ruta}")
    else:
        with ruta.open("r", encoding="utf-8") as archivo:
            resultado = json.load(archivo)

        preparados = preparar_resultados(resultado)

        print("Clasificaciones preparadas:", len(preparados["hallazgos_preparados"]))

        for hallazgo in preparados["hallazgos_preparados"][:5]:
            print(
                hallazgo["codigo"],
                hallazgo["elemento_a"],
                hallazgo["elemento_b"],
            )
