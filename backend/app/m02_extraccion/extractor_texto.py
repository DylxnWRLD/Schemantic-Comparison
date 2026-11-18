from pathlib import Path

import pymupdf


def extraer_textos(ruta_pdf: Path) -> list[dict]:
    """Extrae fragmentos textuales y sus propiedades de un PDF."""

    if not ruta_pdf.is_file():
        raise FileNotFoundError(f"No existe el archivo: {ruta_pdf}")

    textos_extraidos = []

    with pymupdf.open(ruta_pdf) as documento:
        for numero_pagina, pagina in enumerate(documento, start=1):
            datos = pagina.get_text("dict")

            for bloque in datos["blocks"]:
                if "lines" not in bloque:
                    continue

                for linea in bloque["lines"]:
                    for fragmento in linea["spans"]:
                        texto = fragmento["text"].strip()

                        if not texto:
                            continue

                        elemento = {
                            "texto": texto,
                            "pagina": numero_pagina,
                            "coordenadas": tuple(fragmento["bbox"]),
                            "fuente": fragmento["font"],
                            "es_cursiva": bool(
                                fragmento["flags"] & pymupdf.TEXT_FONT_ITALIC
                            ),
                        }

                        textos_extraidos.append(elemento)

    return textos_extraidos


if __name__ == "__main__":
    raiz_backend = Path(__file__).resolve().parents[2]

    ruta_pdf = raiz_backend / "tests" / "EjemploEsquema2.pdf"

    resultados = extraer_textos(ruta_pdf)

    for elemento in resultados:
        print(elemento)
