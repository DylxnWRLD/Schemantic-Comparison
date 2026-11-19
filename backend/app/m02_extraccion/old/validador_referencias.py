from pathlib import Path

from .detector_relaciones import detectar_relaciones
from .asociador_atributos import asociar_atributos


def validar_referencias(ruta_pdf: Path) -> dict:
    """Analiza evidencias de las dependencias referenciales."""

    relaciones = detectar_relaciones(ruta_pdf)
    referencias = asociar_atributos(ruta_pdf)

    # Índice para localizar atributos por relación y nombre
    indice_atributos = {}

    for relacion in relaciones:
        for atributo in relacion["atributos"]:
            identificador = (
                relacion["pagina"],
                relacion["nombre"],
                atributo["nombre"],
            )
            indice_atributos[identificador] = atributo

    resultados = []
    fk_con_referencia = set()

    for referencia in referencias:
        pagina = referencia["pagina"]

        origen_id = (
            pagina,
            referencia["relacion_origen"],
            referencia["atributo_origen"],
        )

        destino_id = (
            pagina,
            referencia["relacion_destino"],
            referencia["atributo_destino"],
        )

        atributo_origen = indice_atributos.get(origen_id)
        atributo_destino = indice_atributos.get(destino_id)

        conexion_completa = (
            referencia["punta_detectada"]
            and referencia["estado_atributo_origen"] == "asociado"
            and referencia["estado_atributo_destino"] == "asociado"
            and atributo_origen is not None
            and atributo_destino is not None
        )

        cursiva_origen = (
            atributo_origen["es_fk"] if atributo_origen is not None else False
        )

        pk_destino = (
            atributo_destino["es_pk"] if atributo_destino is not None else False
        )

        observaciones = []

        if not conexion_completa:
            observaciones.append("Referencia geométrica incompleta o ambigua.")
        else:
            fk_con_referencia.add(origen_id)

            if not cursiva_origen:
                observaciones.append("El atributo de origen no está en cursiva.")

            if not pk_destino:
                observaciones.append(
                    "El atributo de destino no está marcado "
                    "como parte de la llave primaria."
                )

        resultados.append(
            {
                **referencia,
                "conexion_completa": conexion_completa,
                "cursiva_origen": cursiva_origen,
                "pk_destino": pk_destino,
                "observaciones": observaciones,
            }
        )

    # Atributos marcados en cursiva sin referencia asociada
    fk_sin_referencia = []

    for identificador, atributo in indice_atributos.items():
        if atributo["es_fk"] and identificador not in fk_con_referencia:
            pagina, relacion, nombre = identificador

            fk_sin_referencia.append(
                {
                    "pagina": pagina,
                    "relacion": relacion,
                    "atributo": nombre,
                    "observacion": (
                        "Marcado en cursiva sin una referencia "
                        "geométrica completa identificada."
                    ),
                }
            )

    return {
        "referencias": resultados,
        "fk_sin_referencia": fk_sin_referencia,
    }


if __name__ == "__main__":
    raiz_backend = Path(__file__).resolve().parents[2]
    ruta_pdf = raiz_backend / "tests" / "EjemploEsquema3.pdf"

    resultado = validar_referencias(ruta_pdf)

    print("\n--- REFERENCIAS ---")

    for referencia in resultado["referencias"]:
        print(
            f"\n{referencia['relacion_origen']}."
            f"{referencia['atributo_origen']} → "
            f"{referencia['relacion_destino']}."
            f"{referencia['atributo_destino']}"
        )

        print(
            "Conexión completa:",
            referencia["conexion_completa"],
        )

        print(
            "Cursiva en origen:",
            referencia["cursiva_origen"],
        )

        print(
            "PK en destino:",
            referencia["pk_destino"],
        )

        print(
            "Observaciones:",
            referencia["observaciones"],
        )

    print("\n--- FK SIN REFERENCIA IDENTIFICADA ---")

    for atributo in resultado["fk_sin_referencia"]:
        print(f"{atributo['relacion']}." f"{atributo['atributo']}")
