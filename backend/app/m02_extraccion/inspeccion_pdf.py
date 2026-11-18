from pathlib import Path

import pymupdf


def inspeccionar_pdf(ruta_pdf: Path) -> None:
    """Muestra información textual y gráfica de un PDF."""

    if not ruta_pdf.is_file():
        raise FileNotFoundError(f"No existe el archivo: {ruta_pdf}")

    with pymupdf.open(ruta_pdf) as documento:
        print(f"Documento: {ruta_pdf.name}")
        print(f"Número de páginas: {len(documento)}")

        for numero_pagina, pagina in enumerate(documento, start=1):
            print(f"\n--- PÁGINA {numero_pagina} ---")

            # Extraer información detallada del texto
            datos = pagina.get_text("dict")

            for bloque in datos["blocks"]:
                if "lines" not in bloque:
                    continue

                for linea in bloque["lines"]:
                    for fragmento in linea["spans"]:
                        print(
                            {
                                "texto": fragmento["text"],
                                "fuente": fragmento["font"],
                                "flags": fragmento["flags"],
                                "coordenadas": fragmento["bbox"],
                            }
                        )

            # Examinar los elementos vectoriales
            dibujos = pagina.get_drawings()

            print(f"\nElementos gráficos: {len(dibujos)}")

            for indice, dibujo in enumerate(dibujos):
                print(f"\n--- DIBUJO {indice} ---")

                print("Tipo:", dibujo["type"])
                print("Rectángulo:", tuple(dibujo["rect"]))

                for operacion in dibujo["items"]:
                    print("Operación:", operacion)


if __name__ == "__main__":
    raiz_backend = Path(__file__).resolve().parents[2]

    ruta_pdf = raiz_backend / "tests" / "EjemploEsquema2.pdf"

    inspeccionar_pdf(ruta_pdf)
