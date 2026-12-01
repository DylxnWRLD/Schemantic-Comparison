"""Integra la extracción de M-02 y resuelve la participación en llaves foráneas.

Una cursiva aislada es un indicio tipográfico; una referencia geométrica
completa identifica el atributo de origen como parte de una llave foránea.
"""

from pathlib import Path

from .detector_relaciones import detectar_relaciones
from .detector_referencias import validar_referencias
from .diagnosticos import generar_diagnosticos


def resolver_llaves_foraneas(relaciones: list[dict], referencias: list[dict]) -> None:
    """Consolida la marca FK sin perder la evidencia tipográfica original.

    Modifica las relaciones de esta interpretación, no los archivos PDF.
    Si una referencia es incompleta, no se confirma ninguna FK a partir de ella.
    """
    origenes_confirmados = {
        (
            ref["pagina"],
            ref["relacion_origen"],
            ref["atributo_origen"],
        )
        for ref in referencias
        if ref.get("conexion_completa")
        and ref.get("relacion_origen") is not None
        and ref.get("atributo_origen") is not None
    }

    for relacion in relaciones:
        pagina = relacion["pagina"]
        nombre_relacion = relacion["nombre"]

        for atributo in relacion["atributos"]:
            # En el detector actual, es_fk todavía representa la cursiva.
            cursiva = bool(atributo.get("es_cursiva", atributo.get("es_fk", False)))

            identificador = (
                pagina,
                nombre_relacion,
                atributo["nombre"],
            )

            confirmada = identificador in origenes_confirmados

            atributo["es_cursiva"] = cursiva
            atributo["es_fk"] = confirmada

            atributo["estado_fk"] = (
                "confirmada_por_referencia"
                if confirmada
                else (
                    "indicio_tipografico_sin_referencia"
                    if cursiva
                    else "sin_evidencia_suficiente"
                )
            )


def interpretar_esquema(ruta_pdf: Path) -> dict:
    """Interpreta un PDF y separa referencias completas e incompletas.

    El resultado conserva los mismos campos públicos usados por M-03.
    """
    ruta_pdf = Path(ruta_pdf)

    if not ruta_pdf.is_file():
        raise FileNotFoundError(f"No se encontró el documento: {ruta_pdf}")

    # 1. Detectar las relaciones y sus atributos.
    relaciones = detectar_relaciones(ruta_pdf)

    # 2. Detectar y validar las referencias geométricas.
    validacion = validar_referencias(ruta_pdf)

    dependencias_referenciales = []
    referencias_incompletas = []

    # 3. Separar referencias completas e incompletas.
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

    # 4. Resolver las llaves foráneas mediante las referencias.
    resolver_llaves_foraneas(relaciones, dependencias_referenciales)

    # 5. Construir el resultado de interpretación.
    return {
        "documento": ruta_pdf.name,
        "relaciones": relaciones,
        "dependencias_referenciales": dependencias_referenciales,
        "referencias_incompletas": referencias_incompletas,
        "diagnosticos": generar_diagnosticos(relaciones, validacion),
    }


if __name__ == "__main__":
    raiz_backend = Path(__file__).resolve().parents[2]

    # Cambia únicamente el nombre del PDF.
    archivo_pdf = "EjemploEsquema2.pdf"

    ruta_pdf = raiz_backend / "tests" / archivo_pdf

    resultado = interpretar_esquema(ruta_pdf)

    print("\n--- INTERPRETACIÓN DEL ESQUEMA ---")
    print("Documento:", resultado["documento"])
    print("Relaciones:", len(resultado["relaciones"]))
    print("Referencias completas:", len(resultado["dependencias_referenciales"]))
    print("Referencias incompletas:", len(resultado["referencias_incompletas"]))

    print("\n--- PARTICIPACIÓN EN LLAVES ---")

    for relacion in resultado["relaciones"]:
        print("\n", relacion["nombre"])

        for atributo in relacion["atributos"]:
            print(
                f"  {atributo['nombre']} | "
                f"PK={atributo['es_pk']} | "
                f"cursiva={atributo['es_cursiva']} | "
                f"FK={atributo['es_fk']} | "
                f"estado={atributo['estado_fk']}"
            )

    print("\n--- DIAGNÓSTICOS ---")

    for diagnostico in resultado["diagnosticos"]:
        print(diagnostico)
