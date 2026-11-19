from pathlib import Path
from math import hypot

from .extraccion_pdf import extraer_graficos
from .detector_relaciones import detectar_relaciones

# ==========================================================
# 1. FUNCIONES GEOMÉTRICAS
# ==========================================================


def distancia_a_rectangulo(punto, rectangulo):
    """Distancia mínima entre un punto y un rectángulo."""

    x, y = punto
    x0, y0, x1, y1 = rectangulo

    dx = max(x0 - x, 0, x - x1)
    dy = max(y0 - y, 0, y - y1)

    return hypot(dx, dy)


def distancia_entre_puntos(a, b):
    return hypot(a[0] - b[0], a[1] - b[1])


# ==========================================================
# 2. DETECCIÓN DE CONEXIONES
# ==========================================================


def detectar_conexiones(ruta_pdf: Path) -> list[dict]:
    """Detecta conexiones trazadas y flechas vectoriales rellenas."""

    graficos = extraer_graficos(ruta_pdf)
    conexiones = []

    for grafico in graficos:
        tipo = grafico["tipo_trazado"]

        segmentos = [
            operacion
            for operacion in grafico["operaciones"]
            if operacion["tipo"] == "linea"
        ]

        # Caso 1: conexiones mediante líneas normales.
        if tipo == "s":
            if not segmentos:
                continue

            conexiones.append(
                {
                    "pagina": grafico["pagina"],
                    "indice_grafico": grafico["indice"],
                    "segmentos": segmentos,
                    "inicio": segmentos[0]["inicio"],
                    "fin": segmentos[-1]["fin"],
                    "punta_integrada": False,
                }
            )

        # Caso 2: flechas verdes rellenas del ejemplo 9.
        elif tipo == "f":
            # Se exige geometría compatible con una flecha
            # y no simplemente cualquier trazado relleno.
            if len(segmentos) == 7:
                # Primeros cuatro segmentos: cuerpo.
                # Últimos tres: triángulo de la punta.
                cuerpo = segmentos[:4]
                triangulo = segmentos[4:]

                extremo_a = cuerpo[0]["inicio"]
                extremo_b = cuerpo[2]["fin"]

                origen = (
                    (extremo_a[0] + extremo_b[0]) / 2,
                    (extremo_a[1] + extremo_b[1]) / 2,
                )

                destino = triangulo[0]["fin"]

            elif len(segmentos) == 3 and any(
                op["tipo"] == "rectangulo" for op in grafico["operaciones"]
            ):
                # Variante con cuerpo rectangular.
                rectangulo = next(
                    op["coordenadas"]
                    for op in grafico["operaciones"]
                    if op["tipo"] == "rectangulo"
                )

                punta = segmentos[0]["fin"]

                x0, y0, x1, y1 = rectangulo

                # Extremo del rectángulo opuesto a la punta.
                if abs(punta[0] - x0) < abs(punta[0] - x1):
                    origen = (x1, (y0 + y1) / 2)
                else:
                    origen = (x0, (y0 + y1) / 2)

                destino = punta

            else:
                continue

            conexiones.append(
                {
                    "pagina": grafico["pagina"],
                    "indice_grafico": grafico["indice"],
                    "segmentos": segmentos,
                    "inicio": origen,
                    "fin": destino,
                    "punta_integrada": True,
                }
            )

    return conexiones


# ==========================================================
# 3. DETECCIÓN DE PUNTAS DE FLECHA
# ==========================================================
def detectar_puntas_flecha(graficos: list[dict]) -> list[dict]:
    """Identifica trazados rellenos pequeños que podrían ser flechas."""

    puntas = []

    for grafico in graficos:
        if grafico["tipo_trazado"] != "f":
            continue

        x0, y0, x1, y1 = grafico["coordenadas"]

        if x1 - x0 > 15 or y1 - y0 > 15:
            continue

        segmentos = [
            operacion
            for operacion in grafico["operaciones"]
            if operacion["tipo"] == "linea"
        ]

        if len(segmentos) < 3:
            continue

        puntas.append(
            {
                "pagina": grafico["pagina"],
                "centro": (
                    (x0 + x1) / 2,
                    (y0 + y1) / 2,
                ),
            }
        )

    return puntas


def extremo_con_flecha(
    conexion: dict,
    puntas: list[dict],
    tolerancia: float = 8.0,
):
    """Determina qué extremo de la conexión tiene una flecha."""

    inicio = conexion["inicio"]
    fin = conexion["fin"]

    candidatos = []

    for punta in puntas:
        if punta["pagina"] != conexion["pagina"]:
            continue

        centro = punta["centro"]

        distancia_inicio = distancia_entre_puntos(inicio, centro)
        distancia_fin = distancia_entre_puntos(fin, centro)

        if distancia_inicio <= tolerancia:
            candidatos.append(("inicio", distancia_inicio))

        if distancia_fin <= tolerancia:
            candidatos.append(("fin", distancia_fin))

    if not candidatos:
        return None

    candidatos.sort(key=lambda item: item[1])

    return candidatos[0][0]


# ==========================================================
# 4. ASOCIACIÓN DE RELACIONES
# ==========================================================


def encontrar_relacion(
    punto,
    pagina,
    relaciones,
    tolerancia=12.0,
):
    """Encuentra la relación más cercana a un extremo."""

    candidatos = []

    for relacion in relaciones:
        if relacion["pagina"] != pagina:
            continue

        distancia = distancia_a_rectangulo(
            punto,
            relacion["coordenadas"],
        )

        if distancia <= tolerancia:
            candidatos.append((distancia, relacion))

    if not candidatos:
        return None

    candidatos.sort(key=lambda item: item[0])

    return candidatos[0][1]


def asociar_referencias(ruta_pdf: Path) -> list[dict]:
    """Asocia conexiones orientadas con relaciones."""

    conexiones = detectar_conexiones(ruta_pdf)
    relaciones = detectar_relaciones(ruta_pdf)
    graficos = extraer_graficos(ruta_pdf)

    puntas = detectar_puntas_flecha(graficos)

    resultados = []

    for conexion in conexiones:
        pagina = conexion["pagina"]

        relacion_inicio = encontrar_relacion(conexion["inicio"], pagina, relaciones)

        relacion_fin = encontrar_relacion(conexion["fin"], pagina, relaciones)

        if conexion.get("punta_integrada"):
            punta = "fin"
        else:
            punta = extremo_con_flecha(conexion, puntas)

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
            # No inferimos la orientación sin evidencia.
            continue

        if origen is None or destino is None:
            continue

        if origen is destino:
            continue

        resultados.append(
            {
                "pagina": pagina,
                "dibujo": conexion["indice_grafico"],
                "relacion_origen": origen["nombre"],
                "relacion_destino": destino["nombre"],
                "punto_origen": punto_origen,
                "punto_destino": punto_destino,
                "punta_detectada": True,
                "estado": "orientada",
            }
        )

    return resultados


# ==========================================================
# 5. ASOCIACIÓN DE ATRIBUTOS
# ==========================================================


def localizar_atributo(
    punto,
    relacion,
    tolerancia=8.0,
):
    """Identifica el atributo cercano al extremo de una flecha."""

    if punto is None or relacion is None:
        return {"atributo": None, "estado": "sin_asociacion"}

    distancias = []

    for atributo in relacion["atributos"]:
        distancia = distancia_a_rectangulo(
            punto,
            atributo["coordenadas"],
        )

        if distancia <= tolerancia:
            distancias.append((distancia, atributo))

    if not distancias:
        return {"atributo": None, "estado": "sin_asociacion"}

    distancias.sort(key=lambda item: item[0])
    minima = distancias[0][0]

    candidatos = [
        atributo for distancia, atributo in distancias if distancia - minima <= 1.0
    ]

    if len(candidatos) != 1:
        return {
            "atributo": None,
            "estado": "ambiguo",
            "candidatos": [a["nombre"] for a in candidatos],
        }

    return {
        "atributo": candidatos[0]["nombre"],
        "estado": "asociado",
    }


def asociar_atributos(ruta_pdf: Path) -> list[dict]:
    """Asocia referencias con atributos de origen y destino."""

    relaciones = detectar_relaciones(ruta_pdf)
    referencias = asociar_referencias(ruta_pdf)

    indice = {(r["pagina"], r["nombre"]): r for r in relaciones}

    resultados = []

    for referencia in referencias:
        pagina = referencia["pagina"]

        origen = indice.get((pagina, referencia["relacion_origen"]))

        destino = indice.get((pagina, referencia["relacion_destino"]))

        resultado_origen = localizar_atributo(referencia["punto_origen"], origen)

        resultado_destino = localizar_atributo(referencia["punto_destino"], destino)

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


# ==========================================================
# 6. VALIDACIÓN DE REFERENCIAS
# ==========================================================


def validar_referencias(ruta_pdf: Path) -> dict:
    """Contrasta las referencias con las marcas de llaves."""

    relaciones = detectar_relaciones(ruta_pdf)
    referencias = asociar_atributos(ruta_pdf)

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

        origen = indice_atributos.get(origen_id)
        destino = indice_atributos.get(destino_id)

        completa = (
            referencia["punta_detectada"]
            and referencia["estado_atributo_origen"] == "asociado"
            and referencia["estado_atributo_destino"] == "asociado"
            and origen is not None
            and destino is not None
        )

        cursiva = origen["es_fk"] if origen else False
        pk_destino = destino["es_pk"] if destino else False

        observaciones = []

        if not completa:
            observaciones.append("Referencia geométrica incompleta o ambigua.")
        else:
            fk_con_referencia.add(origen_id)

            if not cursiva:
                observaciones.append("El atributo de origen no está en cursiva.")

            if not pk_destino:
                observaciones.append("El atributo de destino no está marcado como PK.")

        resultados.append(
            {
                **referencia,
                "conexion_completa": completa,
                "cursiva_origen": cursiva,
                "pk_destino": pk_destino,
                "observaciones": observaciones,
            }
        )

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


# ==========================================================
# EJECUCIÓN INDIVIDUAL
# ==========================================================

if __name__ == "__main__":
    raiz_backend = Path(__file__).resolve().parents[2]
    ruta_pdf = raiz_backend / "tests" / "EjemploEsquema9.pdf"

    resultado = validar_referencias(ruta_pdf)

    print("\n--- REFERENCIAS ---")

    for referencia in resultado["referencias"]:
        print(
            referencia["relacion_origen"],
            referencia["atributo_origen"],
            "→",
            referencia["relacion_destino"],
            referencia["atributo_destino"],
        )

    print("\n--- FK SIN REFERENCIA ---")

    for atributo in resultado["fk_sin_referencia"]:
        print(atributo["relacion"], atributo["atributo"])

