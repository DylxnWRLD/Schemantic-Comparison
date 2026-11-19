from pathlib import Path

from .detector_subrayados import detectar_subrayados
from .extractor_graficos import extraer_graficos


def obtener_celdas(graficos: list[dict]) -> list[dict]:
    """Obtiene los rectángulos candidatos a celdas."""

    celdas = []

    for grafico in graficos:
        if grafico["tipo_trazado"] not in ("s", "fs"):
            continue

        for operacion in grafico["operaciones"]:
            if operacion["tipo"] != "rectangulo":
                continue

            x0, y0, x1, y1 = operacion["coordenadas"]

            ancho = x1 - x0
            alto = y1 - y0

            # Excluir subrayados y rectángulos demasiado pequeños
            if ancho < 15 or alto < 10:
                continue

            celdas.append(
                {"pagina": grafico["pagina"], "coordenadas": (x0, y0, x1, y1)}
            )

    return celdas


def agrupar_celdas(celdas: list[dict]) -> list[dict]:
    """Agrupa celdas por fila y continuidad horizontal."""

    filas = []

    # Primera etapa: agrupar por posición vertical
    for celda in sorted(
        celdas,
        key=lambda c: (
            c["pagina"],
            c["coordenadas"][1],
        ),
    ):
        pagina = celda["pagina"]
        y0 = celda["coordenadas"][1]

        fila_encontrada = None

        for fila in filas:
            if fila["pagina"] == pagina and abs(fila["y0"] - y0) <= 4:
                fila_encontrada = fila
                break

        if fila_encontrada is None:
            filas.append(
                {
                    "pagina": pagina,
                    "y0": y0,
                    "celdas": [celda],
                }
            )
        else:
            fila_encontrada["celdas"].append(celda)

    # Segunda etapa: separar conjuntos horizontales
    grupos = []

    for fila in filas:
        celdas_ordenadas = sorted(
            fila["celdas"],
            key=lambda c: c["coordenadas"][0],
        )

        grupo_actual = []

        for celda in celdas_ordenadas:
            if grupo_actual:
                anterior = grupo_actual[-1]

                fin_anterior = anterior["coordenadas"][2]
                inicio_actual = celda["coordenadas"][0]

                distancia = inicio_actual - fin_anterior

                # Separar celdas si existe un espacio grande
                if distancia > 12:
                    grupos.append(
                        {
                            "pagina": fila["pagina"],
                            "y0": fila["y0"],
                            "celdas": grupo_actual,
                        }
                    )

                    grupo_actual = []

            grupo_actual.append(celda)

        if grupo_actual:
            grupos.append(
                {
                    "pagina": fila["pagina"],
                    "y0": fila["y0"],
                    "celdas": grupo_actual,
                }
            )

    return grupos


def detectar_relaciones(ruta_pdf: Path) -> list[dict]:
    """Reconoce relaciones y asocia sus atributos."""

    textos = detectar_subrayados(ruta_pdf)
    graficos = extraer_graficos(ruta_pdf)

    celdas = obtener_celdas(graficos)
    grupos = agrupar_celdas(celdas)

    relaciones = []

    for grupo in grupos:
        pagina = grupo["pagina"]
        celdas_grupo = grupo["celdas"]

        inicio_fila = min(celda["coordenadas"][1] for celda in celdas_grupo)

        inicio_x = min(celda["coordenadas"][0] for celda in celdas_grupo)

        fin_x = max(celda["coordenadas"][2] for celda in celdas_grupo)

        # Encontrar el límite inferior de las filas anteriores
        fin_anterior = max(
            (
                max(celda["coordenadas"][3] for celda in otro["celdas"])
                for otro in grupos
                if (
                    otro["pagina"] == pagina
                    and max(celda["coordenadas"][3] for celda in otro["celdas"])
                    < inicio_fila
                )
            ),
            default=0,
        )

        # 1. Asociar textos con sus celdas
        atributos = []
        textos_asociados = set()

        for indice, texto in enumerate(textos):
            if texto["pagina"] != pagina:
                continue

            tx0, ty0, tx1, ty1 = texto["coordenadas"]

            centro_x = (tx0 + tx1) / 2
            centro_y = (ty0 + ty1) / 2

            for celda in celdas_grupo:
                x0, y0, x1, y1 = celda["coordenadas"]

                if x0 <= centro_x <= x1 and y0 <= centro_y <= y1:

                    atributos.sort(key=lambda atributo: atributo["coordenadas"][0])

                    atributos.append(
                        {
                            "nombre": texto["texto"],
                            "es_pk": texto["esta_subrayado"],
                            "es_fk": texto["es_cursiva"],
                            "coordenadas": celda["coordenadas"],
                        }
                    )

                    textos_asociados.add(indice)
                    break

        # 2. Buscar encabezados encima del grupo
        candidatos = []

        for indice, texto in enumerate(textos):
            if indice in textos_asociados:
                continue

            if texto["pagina"] != pagina:
                continue

            tx0, ty0, tx1, ty1 = texto["coordenadas"]

            centro_x = (tx0 + tx1) / 2

            if (
                ty1 <= inicio_fila
                and ty0 >= fin_anterior
                and inicio_fila - ty1 <= 40
                and inicio_x - 20 <= centro_x <= fin_x + 20
            ):
                candidatos.append(texto)

        if not candidatos or not atributos:
            continue

        # 3. Seleccionar el encabezado más cercano
        encabezado = max(
            candidatos,
            key=lambda texto: texto["coordenadas"][1],
        )

        # 4. Ordenar atributos de izquierda a derecha
        # según sus coordenadas originales
        posiciones = {
            indice: texto["coordenadas"][0] for indice, texto in enumerate(textos)
        }

        # 5. Construir la relación

        relaciones.append(
            {
                "nombre": encabezado["texto"],
                "pagina": pagina,
                "coordenadas": (
                    inicio_x,
                    inicio_fila,
                    fin_x,
                    max(celda["coordenadas"][3] for celda in celdas_grupo),
                ),
                "atributos": atributos,
                "llave_primaria": [
                    atributo["nombre"] for atributo in atributos if atributo["es_pk"]
                ],
            }
        )

    return relaciones


if __name__ == "__main__":
    raiz_backend = Path(__file__).resolve().parents[2]

    ruta_pdf = raiz_backend / "tests" / "EjemploEsquema4.pdf"

    relaciones = detectar_relaciones(ruta_pdf)

    for relacion in relaciones:
        print(f"\nRELACIÓN: {relacion['nombre']}")
        print("Atributos:", relacion["atributos"])
        print("Llave primaria:", relacion["llave_primaria"])
