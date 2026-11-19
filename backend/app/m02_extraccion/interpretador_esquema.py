from pathlib import Path

from .detector_relaciones import detectar_relaciones
from .detector_referencias import validar_referencias


def interpretar_esquema(ruta_pdf: Path) -> dict:
    """
    Integra relaciones, atributos, llaves y referencias
    observables de un esquema relacional en PDF.
    """

    ruta_pdf = Path(ruta_pdf)

    if not ruta_pdf.is_file():
        raise FileNotFoundError(f"No se encontró el documento: {ruta_pdf}")

    # 1. Identificar relaciones y atributos.
    relaciones = detectar_relaciones(ruta_pdf)

    # 2. Identificar y validar referencias.
    validacion = validar_referencias(ruta_pdf)

    dependencias_referenciales = []
    observaciones = []

    # 3. Organizar las referencias detectadas.
    for referencia in validacion["referencias"]:

        dependencia = {
            "pagina": referencia["pagina"],
            "relacion_origen": referencia["relacion_origen"],
            "atributo_origen": referencia["atributo_origen"],
            "relacion_destino": referencia["relacion_destino"],
            "atributo_destino": referencia["atributo_destino"],
            "conexion_completa": referencia["conexion_completa"],
            "evidencia": {
                "dibujo": referencia["dibujo"],
                "punta_detectada": referencia["punta_detectada"],
                "cursiva_origen": referencia["cursiva_origen"],
                "pk_destino": referencia["pk_destino"],
            },
        }

        dependencias_referenciales.append(dependencia)

        for mensaje in referencia["observaciones"]:
            observaciones.append(
                {
                    "tipo": "referencia",
                    "pagina": referencia["pagina"],
                    "relacion_origen": referencia["relacion_origen"],
                    "atributo_origen": referencia["atributo_origen"],
                    "descripcion": mensaje,
                }
            )

    # 4. Incorporar atributos FK sin referencia observada.
    for atributo in validacion["fk_sin_referencia"]:
        observaciones.append(
            {
                "tipo": "fk_sin_referencia",
                "pagina": atributo["pagina"],
                "relacion": atributo["relacion"],
                "atributo": atributo["atributo"],
                "descripcion": atributo["observacion"],
            }
        )

    # 5. Construir la representación interpretada.
    return {
        "documento": ruta_pdf.name,
        "relaciones": relaciones,
        "dependencias_referenciales": dependencias_referenciales,
        "observaciones": observaciones,
    }


if __name__ == "__main__":

    raiz_backend = Path(__file__).resolve().parents[2]
    ruta_pdf = raiz_backend / "tests" / "EjemploEsquema4.pdf"

    resultado = interpretar_esquema(ruta_pdf)

    print("\n--- INTERPRETACIÓN DEL ESQUEMA ---")
    print("Documento:", resultado["documento"])

    print("\nRelaciones:", len(resultado["relaciones"]))

    print(
        "Atributos:",
        sum(len(relacion["atributos"]) for relacion in resultado["relaciones"]),
    )

    print(
        "Dependencias referenciales:",
        len(resultado["dependencias_referenciales"]),
    )

    print("\n--- OBSERVACIONES ---")

    for observacion in resultado["observaciones"]:
        print(observacion)
