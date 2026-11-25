"""Integración de los resultados de M-02 para el modelado posterior en M-03."""

from pathlib import Path

from .detector_relaciones import detectar_relaciones
from .detector_referencias import validar_referencias
from .diagnosticos import generar_diagnosticos


def interpretar_esquema(ruta_pdf: Path) -> dict:
    """Interpreta un esquema PDF y separa referencias confirmadas de incompletas.

    Las conexiones incompletas se conservan como evidencia, pero no se envían
    a M-03 como dependencias referenciales confirmadas.
    """
    ruta_pdf = Path(ruta_pdf)
    if not ruta_pdf.is_file():
        raise FileNotFoundError(f"No se encontró el documento: {ruta_pdf}")

    relaciones = detectar_relaciones(ruta_pdf)
    validacion = validar_referencias(ruta_pdf)

    dependencias_referenciales = []
    referencias_incompletas = []

    for referencia in validacion["referencias"]:
        evidencia = {
            "dibujo": referencia["dibujo"],
            "punta_detectada": referencia["punta_detectada"],
            "cursiva_origen": referencia["cursiva_origen"],
            "pk_destino": referencia["pk_destino"],
            "estado_atributo_origen": referencia.get("estado_atributo_origen"),
            "estado_atributo_destino": referencia.get("estado_atributo_destino"),
            "candidatos_origen": list(referencia.get("candidatos_origen", [])),
            "candidatos_destino": list(referencia.get("candidatos_destino", [])),
        }

        dependencia = {
            "pagina": referencia["pagina"],
            "relacion_origen": referencia["relacion_origen"],
            "atributo_origen": referencia["atributo_origen"],
            "relacion_destino": referencia["relacion_destino"],
            "atributo_destino": referencia["atributo_destino"],
            "conexion_completa": referencia["conexion_completa"],
            "evidencia": evidencia,
        }

        if referencia["conexion_completa"]:
            dependencias_referenciales.append(dependencia)
        else:
            referencias_incompletas.append(dependencia)

    return {
        "documento": ruta_pdf.name,
        "relaciones": relaciones,
        "dependencias_referenciales": dependencias_referenciales,
        "referencias_incompletas": referencias_incompletas,
        "diagnosticos": generar_diagnosticos(relaciones, validacion),
    }


if __name__ == "__main__":
    raiz_backend = Path(__file__).resolve().parents[2]
    ruta_pdf = raiz_backend / "tests" / "diag" / "DIAG 03.pdf"
    resultado = interpretar_esquema(ruta_pdf)

    print("\n--- INTERPRETACIÓN DEL ESQUEMA ---")
    print("Documento:", resultado["documento"])
    print("Relaciones:", len(resultado["relaciones"]))
    print("Atributos:", sum(len(r["atributos"]) for r in resultado["relaciones"]))
    print("Dependencias referenciales completas:", len(resultado["dependencias_referenciales"]))
    print("Referencias incompletas:", len(resultado["referencias_incompletas"]))

    print("\n--- DIAGNÓSTICOS ---")
    for diagnostico in resultado["diagnosticos"]:
        print(diagnostico)
