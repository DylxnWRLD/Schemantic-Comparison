from pathlib import Path
from math import hypot

from .extraccion_pdf import extraer_graficos
from .detector_relaciones import detectar_relaciones


# UTILIDADES GEOMÉTRICAS
def distancia_a_rectangulo(punto, rectangulo):
    x, y = punto
    x0, y0, x1, y1 = rectangulo
    return hypot(max(x0 - x, 0, x - x1), max(y0 - y, 0, y - y1))


def distancia_entre_puntos(a, b):
    return hypot(a[0] - b[0], a[1] - b[1])


# CONEXIONES VECTORIALES
def detectar_conexiones(ruta_pdf: Path) -> list[dict]:
    """Obtiene conexiones candidatas. Una línea no es automáticamente una referencia."""
    conexiones = []

    for grafico in extraer_graficos(ruta_pdf):
        tipo = grafico["tipo_trazado"]
        segmentos = [op for op in grafico["operaciones"] if op["tipo"] == "linea"]

        if tipo == "s":
            if not segmentos:
                continue
            inicio = segmentos[0]["inicio"]
            fin = segmentos[-1]["fin"]
            integrada = False

        elif tipo == "f":
            if len(segmentos) == 7:
                cuerpo = segmentos[:4]
                triangulo = segmentos[4:]
                a, b = cuerpo[0]["inicio"], cuerpo[2]["fin"]
                inicio = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
                fin = triangulo[0]["fin"]
            elif len(segmentos) == 3 and any(
                op["tipo"] == "rectangulo" for op in grafico["operaciones"]
            ):
                rect = next(
                    op["coordenadas"]
                    for op in grafico["operaciones"]
                    if op["tipo"] == "rectangulo"
                )
                fin = segmentos[0]["fin"]
                x0, y0, x1, y1 = rect
                if abs(fin[0] - x0) < abs(fin[0] - x1):
                    inicio = (x1, (y0 + y1) / 2)
                else:
                    inicio = (x0, (y0 + y1) / 2)
            else:
                continue
            integrada = True
        else:
            continue

        conexiones.append(
            {
                "pagina": grafico["pagina"],
                "indice_grafico": grafico["indice"],
                "segmentos": segmentos,
                "inicio": inicio,
                "fin": fin,
                "punta_integrada": integrada,
            }
        )

    return conexiones


# PUNTAS DE FLECHA
def detectar_puntas_flecha(graficos: list[dict]) -> list[dict]:
    puntas = []
    for grafico in graficos:
        if grafico["tipo_trazado"] != "f":
            continue
        x0, y0, x1, y1 = grafico["coordenadas"]
        if x1 - x0 > 15 or y1 - y0 > 15:
            continue
        segmentos = [op for op in grafico["operaciones"] if op["tipo"] == "linea"]
        if len(segmentos) < 3:
            continue
        puntas.append(
            {
                "pagina": grafico["pagina"],
                "centro": ((x0 + x1) / 2, (y0 + y1) / 2),
            }
        )
    return puntas


def extremo_con_flecha(conexion: dict, puntas: list[dict], tolerancia=8.0):
    candidatos = []
    for punta in puntas:
        if punta["pagina"] != conexion["pagina"]:
            continue
        for nombre in ("inicio", "fin"):
            distancia = distancia_entre_puntos(conexion[nombre], punta["centro"])
            if distancia <= tolerancia:
                candidatos.append((distancia, nombre))
    return min(candidatos)[1] if candidatos else None


# ASOCIACIÓN DE RELACIONES
def encontrar_relacion(punto, pagina, relaciones, tolerancia=12.0):
    candidatos = []
    for relacion in relaciones:
        if relacion["pagina"] != pagina:
            continue
        distancia = distancia_a_rectangulo(punto, relacion["coordenadas"])
        if distancia <= tolerancia:
            candidatos.append((distancia, relacion))
    return min(candidatos, key=lambda x: x[0])[1] if candidatos else None


def asociar_referencias(ruta_pdf: Path) -> list[dict]:
    """Conserva referencias orientadas aunque falte uno de sus extremos.

    Solo se considera candidata una conexión con punta reconocida y
    al menos una relación asociada. Así se evitan líneas decorativas.
    """
    relaciones = detectar_relaciones(ruta_pdf)
    conexiones = detectar_conexiones(ruta_pdf)
    puntas = detectar_puntas_flecha(extraer_graficos(ruta_pdf))
    resultados = []

    for conexion in conexiones:
        pagina = conexion["pagina"]
        punta = (
            "fin"
            if conexion["punta_integrada"]
            else extremo_con_flecha(conexion, puntas)
        )
        if punta is None:
            continue  # Una línea sin orientación no es evidencia suficiente.

        relacion_inicio = encontrar_relacion(conexion["inicio"], pagina, relaciones)
        relacion_fin = encontrar_relacion(conexion["fin"], pagina, relaciones)

        if punta == "fin":
            origen, destino = relacion_inicio, relacion_fin
            punto_origen, punto_destino = conexion["inicio"], conexion["fin"]
        else:
            origen, destino = relacion_fin, relacion_inicio
            punto_origen, punto_destino = conexion["fin"], conexion["inicio"]

        if origen is None and destino is None:
            continue  # Sin relación asociada no puede atribuirse al esquema.
        if origen is not None and origen is destino:
            continue  # Mantiene el comportamiento previo para autorreferencias.

        resultados.append(
            {
                "pagina": pagina,
                "dibujo": conexion["indice_grafico"],
                "relacion_origen": origen["nombre"] if origen else None,
                "relacion_destino": destino["nombre"] if destino else None,
                "punto_origen": punto_origen,
                "punto_destino": punto_destino,
                "punta_detectada": True,
                "estado": "orientada" if origen and destino else "relacion_incompleta",
            }
        )

    return resultados


# ASOCIACIÓN DE ATRIBUTOS
def localizar_atributo(punto, relacion, tolerancia=8.0):
    if punto is None or relacion is None:
        return {"atributo": None, "estado": "sin_asociacion"}

    distancias = []
    for atributo in relacion["atributos"]:
        distancia = distancia_a_rectangulo(punto, atributo["coordenadas"])
        if distancia <= tolerancia:
            distancias.append((distancia, atributo))

    if not distancias:
        return {"atributo": None, "estado": "sin_asociacion"}

    minima = min(distancia for distancia, _ in distancias)
    candidatos = [
        atributo for distancia, atributo in distancias if distancia - minima <= 1.0
    ]
    if len(candidatos) != 1:
        return {
            "atributo": None,
            "estado": "ambiguo",
            "candidatos": [a["nombre"] for a in candidatos],
        }
    return {"atributo": candidatos[0]["nombre"], "estado": "asociado"}


def asociar_atributos(ruta_pdf: Path) -> list[dict]:
    relaciones = detectar_relaciones(ruta_pdf)
    indice = {(r["pagina"], r["nombre"]): r for r in relaciones}
    resultados = []

    for referencia in asociar_referencias(ruta_pdf):
        pagina = referencia["pagina"]
        origen = indice.get((pagina, referencia["relacion_origen"]))
        destino = indice.get((pagina, referencia["relacion_destino"]))
        asociado_origen = localizar_atributo(referencia["punto_origen"], origen)
        asociado_destino = localizar_atributo(referencia["punto_destino"], destino)

        resultados.append(
            {
                **referencia,
                "atributo_origen": asociado_origen["atributo"],
                "atributo_destino": asociado_destino["atributo"],
                "estado_atributo_origen": asociado_origen["estado"],
                "estado_atributo_destino": asociado_destino["estado"],
                "candidatos_origen": asociado_origen.get("candidatos", []),
                "candidatos_destino": asociado_destino.get("candidatos", []),
            }
        )

    return resultados


# VALIDACIÓN
def validar_referencias(ruta_pdf: Path) -> dict:
    """Valida evidencias tipográficas conservando referencias incompletas."""
    relaciones = detectar_relaciones(ruta_pdf)
    referencias = asociar_atributos(ruta_pdf)
    indice = {
        (r["pagina"], r["nombre"], a["nombre"]): a
        for r in relaciones
        for a in r["atributos"]
    }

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
        origen = indice.get(origen_id)
        destino = indice.get(destino_id)

        completa = (
            referencia["punta_detectada"]
            and referencia["estado_atributo_origen"] == "asociado"
            and referencia["estado_atributo_destino"] == "asociado"
            and origen is not None
            and destino is not None
        )
        cursiva = bool(origen and origen["es_fk"])
        pk_destino = bool(destino and destino["es_pk"])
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
    for identificador, atributo in indice.items():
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

    return {"referencias": resultados, "fk_sin_referencia": fk_sin_referencia}

# Main para pruebas rápidas
if __name__ == "__main__":
    raiz_backend = Path(__file__).resolve().parents[2]
    ruta_pdf = raiz_backend / "tests" / "diag" / "DIAG 03.pdf"
    resultado = validar_referencias(ruta_pdf)

    print("\n--- REFERENCIAS ---")
    for referencia in resultado["referencias"]:
        print(
            referencia["relacion_origen"],
            referencia["atributo_origen"],
            "→",
            referencia["relacion_destino"],
            referencia["atributo_destino"],
            "| Completa:",
            referencia["conexion_completa"],
        )
    print("\n--- FK SIN REFERENCIA ---")
    for atributo in resultado["fk_sin_referencia"]:
        print(atributo["relacion"], atributo["atributo"])
