from pathlib import Path

from .extractor_texto import extraer_textos
from .extractor_graficos import extraer_graficos


def es_subrayado(coordenadas_texto: tuple, coordenadas_grafico: tuple) -> bool:
    """Determina si un gráfico parece subrayar un texto."""

    # Coordenadas del texto
    tx0, ty0, tx1, ty1 = coordenadas_texto

    # Coordenadas del gráfico
    gx0, gy0, gx1, gy1 = coordenadas_grafico

    # Dimensiones del texto y del gráfico
    ancho_texto = tx1 - tx0
    ancho_grafico = gx1 - gx0
    alto_grafico = gy1 - gy0

    # Evitar divisiones entre cero
    if ancho_texto <= 0:
        return False

    # Comprobar si el gráfico es horizontal y delgado
    es_delgado = alto_grafico <= 2.0

    # Comparar los extremos horizontales
    coincide_horizontalmente = abs(tx0 - gx0) <= 3.0 and abs(tx1 - gx1) <= 3.0

    # Comprobar que el ancho sea semejante
    proporcion_ancho = ancho_grafico / ancho_texto

    ancho_semejante = 0.85 <= proporcion_ancho <= 1.15

    # Comprobar cercanía a la parte inferior del texto
    esta_en_parte_inferior = ty0 + (ty1 - ty0) * 0.65 <= gy0 and gy1 <= ty1 + 2.0

    return (
        es_delgado
        and coincide_horizontalmente
        and ancho_semejante
        and esta_en_parte_inferior
    )


def detectar_subrayados(ruta_pdf: Path) -> list[dict]:
    """Identifica textos con posibles subrayados."""

    textos = extraer_textos(ruta_pdf)
    graficos = extraer_graficos(ruta_pdf)

    resultados = []

    for texto in textos:
        esta_subrayado = False

        for grafico in graficos:
            # Solo comparar elementos de la misma página
            if texto["pagina"] != grafico["pagina"]:
                continue

            # Buscar líneas y rectángulos horizontales
            for operacion in grafico["operaciones"]:
                if operacion["tipo"] == "rectangulo":
                    coordenadas = operacion["coordenadas"]

                elif operacion["tipo"] == "linea":
                    x0, y0 = operacion["inicio"]
                    x1, y1 = operacion["fin"]

                    coordenadas = (
                        min(x0, x1),
                        min(y0, y1),
                        max(x0, x1),
                        max(y0, y1),
                    )

                else:
                    continue

                if es_subrayado(texto["coordenadas"], coordenadas):
                    esta_subrayado = True
                    break

            if esta_subrayado:
                break

        resultados.append({**texto, "esta_subrayado": esta_subrayado})

    return resultados


if __name__ == "__main__":
    raiz_backend = Path(__file__).resolve().parents[2]

    ruta_pdf = raiz_backend / "tests" / "EjemploEsquema3.pdf"

    resultados = detectar_subrayados(ruta_pdf)

    for elemento in resultados:
        print(
            f"{elemento['texto']}: "
            f"Cursiva={elemento['es_cursiva']}, "
            f"Subrayado={elemento['esta_subrayado']}"
        )
