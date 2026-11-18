from pathlib import Path

import pymupdf


def extraer_graficos(ruta_pdf: Path) -> list[dict]:
    """Extrae los trazados vectoriales de un documento PDF."""

    if not ruta_pdf.is_file():
        raise FileNotFoundError(f"No existe el archivo: {ruta_pdf}")

    graficos_extraidos = []

    with pymupdf.open(ruta_pdf) as documento:
        for numero_pagina, pagina in enumerate(documento, start=1):
            dibujos = pagina.get_drawings()

            for indice, dibujo in enumerate(dibujos):
                operaciones = []

                for operacion in dibujo["items"]:
                    tipo_operacion = operacion[0]

                    if tipo_operacion == "l":
                        datos_operacion = {
                            "tipo": "linea",
                            "inicio": tuple(operacion[1]),
                            "fin": tuple(operacion[2]),
                        }

                    elif tipo_operacion == "re":
                        datos_operacion = {
                            "tipo": "rectangulo",
                            "coordenadas": tuple(operacion[1]),
                        }

                    elif tipo_operacion == "qu":
                        datos_operacion = {
                            "tipo": "cuadrilatero",
                            "puntos": [tuple(punto) for punto in operacion[1]],
                        }

                    else:
                        datos_operacion = {
                            "tipo": tipo_operacion,
                            "datos": repr(operacion[1:]),
                        }

                    operaciones.append(datos_operacion)

                grafico = {
                    "pagina": numero_pagina,
                    "indice": indice,
                    "tipo_trazado": dibujo["type"],
                    "coordenadas": tuple(dibujo["rect"]),
                    "operaciones": operaciones,
                }

                graficos_extraidos.append(grafico)

    return graficos_extraidos


if __name__ == "__main__":
    raiz_backend = Path(__file__).resolve().parents[2]

    ruta_pdf = raiz_backend / "tests" / "EjemploEsquema2.pdf"

    resultados = extraer_graficos(ruta_pdf)

    for grafico in resultados:
        print(grafico)
