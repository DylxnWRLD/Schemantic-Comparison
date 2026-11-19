from pathlib import Path
from pprint import pprint

from .detector_relaciones import detectar_relaciones
from .validador_referencias import validar_referencias


def interpretar_esquema(ruta_pdf: Path) -> dict:
    """Integra los resultados de extracción e interpretación de M-02."""

    relaciones = detectar_relaciones(ruta_pdf)
    validacion = validar_referencias(ruta_pdf)

    referencias = []
    observaciones = []

    # 1. Construir las dependencias referenciales observadas
    for resultado in validacion["referencias"]:
        referencia = {
            "pagina": resultado["pagina"],
            "relacion_origen": resultado["relacion_origen"],
            "atributo_origen": resultado["atributo_origen"],
            "relacion_destino": resultado["relacion_destino"],
            "atributo_destino": resultado["atributo_destino"],
            "conexion_completa": resultado["conexion_completa"],
            "evidencia": {
                "dibujo": resultado["dibujo"],
                "punta_detectada": resultado["punta_detectada"],
                "cursiva_origen": resultado["cursiva_origen"],
                "pk_destino": resultado["pk_destino"],
            },
        }

        referencias.append(referencia)

        for mensaje in resultado["observaciones"]:
            observaciones.append(
                {
                    "tipo": "referencia",
                    "pagina": resultado["pagina"],
                    "dibujo": resultado["dibujo"],
                    "descripcion": mensaje,
                }
            )

    # 2. Registrar marcas FK sin referencia identificada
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

    # 3. Construir la salida consolidada
    esquema = {
        "documento": ruta_pdf.name,
        "relaciones": relaciones,
        "dependencias_referenciales": referencias,
        "observaciones": observaciones,
    }

    return esquema


if __name__ == "__main__":
    raiz_backend = Path(__file__).resolve().parents[2]
    ruta_pdf = raiz_backend / "tests" / "EjemploEsquema3.pdf"

    esquema = interpretar_esquema(ruta_pdf)

    print("\n--- ESQUEMA INTERPRETADO ---")
    pprint(esquema, sort_dicts=False)
