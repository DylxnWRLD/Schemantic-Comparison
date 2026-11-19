from pathlib import Path

from .extractor_graficos import extraer_graficos


def detectar_conexiones(ruta_pdf: Path) -> list[dict]:
    """Identifica trazados candidatos a conexiones referenciales."""

    graficos = extraer_graficos(ruta_pdf)

    conexiones = []

    for grafico in graficos:

        # Considerar inicialmente trazados de contorno
        if grafico["tipo_trazado"] != "s":
            continue

        segmentos = [
            operacion
            for operacion in grafico["operaciones"]
            if operacion["tipo"] == "linea"
        ]

        # Las conexiones de nuestros ejemplos tienen
        # varios segmentos consecutivos
        if not segmentos:
            continue

        conexiones.append(
            {
                "pagina": grafico["pagina"],
                "indice_grafico": grafico["indice"],
                "segmentos": segmentos,
                "inicio": segmentos[0]["inicio"],
                "fin": segmentos[-1]["fin"],
            }
        )

    return conexiones


if __name__ == "__main__":
    raiz_backend = Path(__file__).resolve().parents[2]

    ruta_pdf = raiz_backend / "tests" / "EjemploEsquema2.pdf"

    conexiones = detectar_conexiones(ruta_pdf)

    print(f"Conexiones candidatas: {len(conexiones)}")

    for conexion in conexiones:
        print(f"\nDibujo: {conexion['indice_grafico']}")
        print("Inicio:", conexion["inicio"])
        print("Fin:", conexion["fin"])
        print("Segmentos:", len(conexion["segmentos"]))
