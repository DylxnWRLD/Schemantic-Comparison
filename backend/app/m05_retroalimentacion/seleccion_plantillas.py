"""M-05. Fase 3.3.2: Selección condicional de plantillas."""

import json
from pathlib import Path

RUTA_CATALOGO = Path(__file__).resolve().parent / "catalogo_plantillas.json"


def cargar_catalogo() -> dict:
    """Carga las plantillas disponibles desde el catálogo JSON."""

    if not RUTA_CATALOGO.is_file():
        raise FileNotFoundError(f"No se encontró el catálogo JSON: {RUTA_CATALOGO}")

    with RUTA_CATALOGO.open("r", encoding="utf-8") as archivo:
        datos = json.load(archivo)

    if not isinstance(datos, dict):
        raise ValueError("El catálogo JSON debe ser un diccionario.")

    plantillas = datos.get("plantillas")

    if not isinstance(plantillas, list):
        raise ValueError("El catálogo debe contener una lista de plantillas.")

    catalogo = {}

    for plantilla in plantillas:
        if not isinstance(plantilla, dict):
            raise ValueError("Se encontró una plantilla inválida.")

        codigo = plantilla.get("clasificacion")
        identificador = plantilla.get("identificador")

        if not isinstance(codigo, str) or not codigo.strip():
            raise ValueError("Se encontró una plantilla sin clasificación válida.")

        if not isinstance(identificador, str) or not identificador.strip():
            raise ValueError("Se encontró una plantilla sin identificador válido.")

        catalogo.setdefault(codigo.strip(), []).append(plantilla)

    return catalogo


def seleccionar_plantillas(
    resultados_preparados: dict,
    catalogo: dict,
) -> dict:
    """
    Asocia las clasificaciones de M-04 con las plantillas del catálogo.

    Conserva evidencias, limitaciones, condiciones y variables.
    No vuelve a ejecutar los criterios de comparación de M-04.
    """

    seleccionadas = []
    sin_plantilla = []

    for hallazgo in resultados_preparados["hallazgos_preparados"]:

        codigo = hallazgo["codigo"]
        plantillas = catalogo.get(codigo, [])

        if not plantillas:
            sin_plantilla.append(hallazgo)
            continue

        for plantilla in plantillas:
            seleccionadas.append(
                {
                    "hallazgo": hallazgo,
                    "plantilla": plantilla,
                    "codigo": codigo,
                    "identificador": plantilla["identificador"],
                    "condicion": plantilla.get("condicion"),
                    "variables": plantilla.get("variables", []),
                    "evidencia": hallazgo.get("evidencia", {}),
                    "limitacion": hallazgo.get("limitacion"),
                    "estado_seleccion": "asociada_por_clasificacion",
                }
            )

    return {
        "plantillas_asociadas": seleccionadas,
        "sin_plantilla": sin_plantilla,
    }


if __name__ == "__main__":

    catalogo = cargar_catalogo()

    print("=== PRUEBA M-05: FASE 3.3.2 ===")

    print("Clasificaciones en catálogo:", len(catalogo))

    print(
        "Plantillas disponibles:",
        sum(len(plantillas) for plantillas in catalogo.values()),
    )

    for codigo in ("CORR-01", "DIV-06", "DIAG-01"):
        plantillas = catalogo.get(codigo, [])

        print(codigo, ":", [p["identificador"] for p in plantillas])
