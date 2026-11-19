from pathlib import Path
from math import hypot

from .detector_relaciones import detectar_relaciones
from .asociador_referencias import asociar_referencias


def distancia_a_rectangulo(punto: tuple, rectangulo: tuple) -> float:
    """Calcula la distancia mínima de un punto a una celda."""

    x, y = punto
    x0, y0, x1, y1 = rectangulo

    dx = max(x0 - x, 0, x - x1)
    dy = max(y0 - y, 0, y - y1)

    return hypot(dx, dy)


def localizar_atributo(
    punto: tuple | None,
    relacion: dict | None,
    tolerancia: float = 8.0,
) -> dict:
    """Asocia un extremo con una celda si no hay ambigüedad."""

    if punto is None or relacion is None:
        return {
            "atributo": None,
            "estado": "sin_asociacion",
        }

    distancias = []

    for atributo in relacion["atributos"]:
        distancia = distancia_a_rectangulo(
            punto,
            atributo["coordenadas"],
        )

        if distancia <= tolerancia:
            distancias.append((distancia, atributo))

    if not distancias:
        return {
            "atributo": None,
            "estado": "sin_asociacion",
        }

    distancias.sort(key=lambda elemento: elemento[0])

    distancia_minima = distancias[0][0]

    # Evitar seleccionar arbitrariamente una celda
    # cuando el extremo coincide con un borde compartido.
    candidatos = [
        atributo
        for distancia, atributo in distancias
        if distancia - distancia_minima <= 1.0
    ]

    if len(candidatos) != 1:
        return {
            "atributo": None,
            "estado": "ambiguo",
            "candidatos": [atributo["nombre"] for atributo in candidatos],
        }

    return {
        "atributo": candidatos[0]["nombre"],
        "estado": "asociado",
    }


def asociar_atributos(ruta_pdf: Path) -> list[dict]:
    """Asocia los extremos referenciales con atributos."""

    relaciones = detectar_relaciones(ruta_pdf)
    referencias = asociar_referencias(ruta_pdf)

    indice_relaciones = {
        (relacion["pagina"], relacion["nombre"]): relacion for relacion in relaciones
    }

    resultados = []

    for referencia in referencias:
        pagina = referencia["pagina"]

        origen = indice_relaciones.get((pagina, referencia["relacion_origen"]))

        destino = indice_relaciones.get((pagina, referencia["relacion_destino"]))

        resultado_origen = localizar_atributo(
            referencia["punto_origen"],
            origen,
        )

        resultado_destino = localizar_atributo(
            referencia["punto_destino"],
            destino,
        )

        resultados.append(
            {
                **referencia,
                "atributo_origen": resultado_origen["atributo"],
                "atributo_destino": resultado_destino["atributo"],
                "estado_atributo_origen": resultado_origen["estado"],
                "estado_atributo_destino": resultado_destino["estado"],
                "candidatos_origen": resultado_origen.get("candidatos", []),
                "candidatos_destino": resultado_destino.get("candidatos", []),
            }
        )

    return resultados


if __name__ == "__main__":
    raiz_backend = Path(__file__).resolve().parents[2]

    ruta_pdf = raiz_backend / "tests" / "EjemploEsquema.pdf"

    for referencia in asociar_atributos(ruta_pdf):
        print(
            {
                "origen": referencia["relacion_origen"],
                "atributo_origen": referencia["atributo_origen"],
                "destino": referencia["relacion_destino"],
                "atributo_destino": referencia["atributo_destino"],
                "estado_origen": referencia["estado_atributo_origen"],
                "estado_destino": referencia["estado_atributo_destino"],
            }
        )
