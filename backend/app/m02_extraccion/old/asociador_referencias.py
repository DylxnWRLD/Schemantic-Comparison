from pathlib import Path
from math import hypot

from .detector_referencias import detectar_conexiones
from .detector_relaciones import detectar_relaciones
from .extractor_graficos import extraer_graficos


def distancia_a_rectangulo(punto, rectangulo):
    """Calcula la distancia de un punto a un rectángulo."""

    x, y = punto
    x0, y0, x1, y1 = rectangulo

    dx = max(x0 - x, 0, x - x1)
    dy = max(y0 - y, 0, y - y1)

    return hypot(dx, dy)


def encontrar_relacion(punto, pagina, relaciones, tolerancia=12):
    """Encuentra la relación más cercana a un punto."""

    candidatas = []

    for relacion in relaciones:
        if relacion["pagina"] != pagina:
            continue

        distancia = distancia_a_rectangulo(punto, relacion["coordenadas"])

        if distancia <= tolerancia:
            candidatas.append((distancia, relacion))

    if not candidatas:
        return None

    return min(candidatas, key=lambda x: x[0])[1]


def detectar_puntas_flecha(graficos):
    """Recupera figuras pequeñas compatibles con puntas de flecha."""

    puntas = []

    for grafico in graficos:
        if grafico["tipo_trazado"] != "f":
            continue

        x0, y0, x1, y1 = grafico["coordenadas"]

        if x1 - x0 > 15 or y1 - y0 > 15:
            continue

        lineas = [op for op in grafico["operaciones"] if op["tipo"] == "linea"]

        if len(lineas) < 3:
            continue

        puntas.append(
            {
                "pagina": grafico["pagina"],
                "centro": ((x0 + x1) / 2, (y0 + y1) / 2),
            }
        )

    return puntas


def extremo_con_flecha(conexion, puntas, tolerancia=8):
    """Identifica el extremo cercano a una punta de flecha."""

    for punta in puntas:
        if punta["pagina"] != conexion["pagina"]:
            continue

        inicio = hypot(
            punta["centro"][0] - conexion["inicio"][0],
            punta["centro"][1] - conexion["inicio"][1],
        )

        fin = hypot(
            punta["centro"][0] - conexion["fin"][0],
            punta["centro"][1] - conexion["fin"][1],
        )

        if min(inicio, fin) <= tolerancia:
            return "inicio" if inicio < fin else "fin"

    return None


def asociar_referencias(ruta_pdf: Path) -> list[dict]:
    """Asocia conexiones con relaciones del esquema."""

    relaciones = detectar_relaciones(ruta_pdf)
    conexiones = detectar_conexiones(ruta_pdf)
    graficos = extraer_graficos(ruta_pdf)

    puntas = detectar_puntas_flecha(graficos)
    referencias = []

    for conexion in conexiones:
        punta = extremo_con_flecha(conexion, puntas)

        relacion_inicio = encontrar_relacion(
            conexion["inicio"], conexion["pagina"], relaciones
        )

        relacion_fin = encontrar_relacion(
            conexion["fin"], conexion["pagina"], relaciones
        )

        # Convención utilizada: FK -> relación referenciada
        
        if punta == "fin":
            origen = relacion_inicio
            destino = relacion_fin
            punto_origen = conexion["inicio"]
            punto_destino = conexion["fin"]

        elif punta == "inicio":
            origen = relacion_fin
            destino = relacion_inicio
            punto_origen = conexion["fin"]
            punto_destino = conexion["inicio"]

        else:
            origen = None
            destino = None
            punto_origen = None
            punto_destino = None


        referencias.append(
            {
                "pagina": conexion["pagina"],
                "dibujo": conexion["indice_grafico"],
                "relacion_origen": origen["nombre"] if origen else None,
                "relacion_destino": destino["nombre"] if destino else None,
                "punta_detectada": punta is not None,
                "estado": (
                    "orientada"
                    if punta is not None and origen and destino
                    else "pendiente_revision"
                ),
                "punto_origen": punto_origen,
                "punto_destino": punto_destino,
            }
        )

    return referencias


if __name__ == "__main__":
    raiz_backend = Path(__file__).resolve().parents[2]
    ruta_pdf = raiz_backend / "tests" / "EjemploEsquema4.pdf"

    for referencia in asociar_referencias(ruta_pdf):
        print(referencia)
