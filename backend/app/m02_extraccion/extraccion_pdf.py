from pathlib import Path
import pymupdf as fitz

# ==========================================================
# 1. EXTRACCIÓN DE TEXTOS
# ==========================================================


def extraer_textos(ruta_pdf: Path) -> list[dict]:
    """Extrae los textos y sus propiedades tipográficas."""

    textos = []

    with fitz.open(ruta_pdf) as documento:
        for numero_pagina, pagina in enumerate(documento, start=1):

            contenido = pagina.get_text("dict")

            for bloque in contenido["blocks"]:
                if "lines" not in bloque:
                    continue

                for linea in bloque["lines"]:
                    for span in linea["spans"]:

                        texto = span["text"].strip()

                        if not texto:
                            continue

                        textos.append(
                            {
                                "texto": texto,
                                "pagina": numero_pagina,
                                "coordenadas": tuple(span["bbox"]),
                                "fuente": span["font"],
                                "es_cursiva": bool(span["flags"] & 2),
                            }
                        )

    return textos


# ==========================================================
# 2. EXTRACCIÓN DE ELEMENTOS GRÁFICOS
# ==========================================================


def extraer_graficos(ruta_pdf: Path) -> list[dict]:
    """Extrae rectángulos, líneas y otros trazados vectoriales."""

    graficos = []

    with fitz.open(ruta_pdf) as documento:
        for numero_pagina, pagina in enumerate(documento, start=1):

            dibujos = pagina.get_drawings()

            for indice, dibujo in enumerate(dibujos):
                operaciones = []

                for elemento in dibujo["items"]:

                    tipo = elemento[0]

                    if tipo == "l":
                        inicio = elemento[1]
                        fin = elemento[2]

                        operaciones.append(
                            {
                                "tipo": "linea",
                                "inicio": (inicio.x, inicio.y),
                                "fin": (fin.x, fin.y),
                            }
                        )

                    elif tipo == "re":
                        rectangulo = elemento[1]

                        operaciones.append(
                            {
                                "tipo": "rectangulo",
                                "coordenadas": (
                                    rectangulo.x0,
                                    rectangulo.y0,
                                    rectangulo.x1,
                                    rectangulo.y1,
                                ),
                            }
                        )

                    elif tipo == "qu":
                        cuadrilatero = elemento[1]

                        operaciones.append(
                            {
                                "tipo": "cuadrilatero",
                                "puntos": [
                                    (punto.x, punto.y)
                                    for punto in (
                                        cuadrilatero.ul,
                                        cuadrilatero.ur,
                                        cuadrilatero.ll,
                                        cuadrilatero.lr,
                                    )
                                ],
                            }
                        )

                    else:
                        operaciones.append(
                            {
                                "tipo": str(tipo),
                                "datos": repr(elemento),
                            }
                        )

                graficos.append(
                    {
                        "pagina": numero_pagina,
                        "indice": indice,
                        "tipo_trazado": dibujo["type"],
                        "coordenadas": tuple(dibujo["rect"]),
                        "operaciones": operaciones,
                    }
                )

    return graficos


# ==========================================================
# 3. DETECCIÓN DE SUBRAYADOS
# ==========================================================


def detectar_subrayados(ruta_pdf: Path) -> list[dict]:
    """Identifica los textos que presentan un subrayado gráfico."""

    textos = extraer_textos(ruta_pdf)
    graficos = extraer_graficos(ruta_pdf)

    for texto in textos:

        tx0, ty0, tx1, ty1 = texto["coordenadas"]

        esta_subrayado = False

        
        for grafico in graficos:
            if grafico["pagina"] != texto["pagina"]:
                continue

            # 1. Detectar subrayados como trazados rellenos
            if grafico["tipo_trazado"] == "f":
                gx0, gy0, gx1, gy1 = grafico["coordenadas"]

                ancho = gx1 - gx0
                alto = gy1 - gy0

                if ancho >= 8 and 0 < alto <= 1.5:
                    ancho_texto = tx1 - tx0

                    if ancho_texto > 0:
                        coincidencia = max(
                            0,
                            min(tx1, gx1) - max(tx0, gx0)
                        )

                        proporcion = coincidencia / ancho_texto

                        cerca_del_texto = (
                            ty1 - 5 <= gy0 <= ty1 + 4
                        )

                        if proporcion >= 0.6 and cerca_del_texto:
                            esta_subrayado = True
                            break

            # 2. Detectar subrayados como líneas o rectángulos
            for operacion in grafico["operaciones"]:

                if operacion["tipo"] == "linea":
                    x0, y0 = operacion["inicio"]
                    x1, y1 = operacion["fin"]

                elif operacion["tipo"] == "rectangulo":
                    x0, y0, x1, y1 = operacion["coordenadas"]

                    if y1 - y0 > 3:
                        continue

                else:
                    continue

                # La línea debe ser horizontal
                if abs(y1 - y0) > 2:
                    continue

                inicio_linea = min(x0, x1)
                fin_linea = max(x0, x1)

                ancho_texto = tx1 - tx0

                if ancho_texto <= 0:
                    continue

                coincidencia = max(
                    0,
                    min(tx1, fin_linea) - max(tx0, inicio_linea)
                )

                proporcion = coincidencia / ancho_texto

                cerca_del_texto = (
                    ty1 - 5 <= y0 <= ty1 + 4
                )

                if proporcion >= 0.6 and cerca_del_texto:
                    esta_subrayado = True
                    break

            if esta_subrayado:
                break

        texto["esta_subrayado"] = esta_subrayado

    return textos



# ==========================================================
# 4. INTEGRACIÓN DE ELEMENTOS DEL PDF
# ==========================================================


def extraer_elementos_pdf(ruta_pdf: Path) -> dict:
    """Agrupa la información textual y gráfica del PDF."""

    return {
        "textos": detectar_subrayados(ruta_pdf),
        "graficos": extraer_graficos(ruta_pdf),
    }


# ==========================================================
# EJECUCIÓN INDIVIDUAL
# ==========================================================

if __name__ == "__main__":

    raiz_backend = Path(__file__).resolve().parents[2]

    ruta_pdf = raiz_backend / "tests" / "EjemploEsquema9.pdf"

    resultado = extraer_elementos_pdf(ruta_pdf)

    print("\n--- EXTRACCIÓN DEL PDF ---")

    print("Textos:", len(resultado["textos"]))
    print("Gráficos:", len(resultado["graficos"]))

    print("\n--- TEXTOS Y MARCAS TIPOGRÁFICAS ---")

    for texto in resultado["textos"]:
        print(
            f"{texto['texto']} | "
            f"Cursiva: {texto['es_cursiva']} | "
            f"Subrayado: {texto['esta_subrayado']}"
        )
