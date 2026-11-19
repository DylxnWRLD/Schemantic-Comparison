from pathlib import Path

import pytest

from app.m02_extraccion.detector_referencias import asociar_atributos

CARPETA_PRUEBAS = Path(__file__).resolve().parent


@pytest.mark.parametrize(
    "archivo, referencias_esperadas",
    [
        (
            "EjemploEsquema.pdf",
            {
                ("INSCRIPCIÓN", "correo_estudiante", "ESTUDIANTE", "correo"),
                ("INSCRIPCIÓN", "id_curso", "CURSO", "id_curso"),
            },
        ),
        (
            "EjemploEsquema2.pdf",
            {
                ("CURSADO", "id_alumno", "ALUMNO", "id_alumno"),
                ("CURSADO", "id_materia", "MATERIA", "id_materia"),
            },
        ),
        (
            "EjemploEsquema3.pdf",
            {
                (
                    "Baja_Inventario",
                    "Numero_Inventario",
                    "Equipo_Inventario",
                    "Numero_Inventario",
                ),
                ("Detalle_prestamo", "id_prestamo", "Prestamo", "id_prestamo"),
                (
                    "Detalle_prestamo",
                    "numero_inventario",
                    "Equipo_Inventario",
                    "Numero_Inventario",
                ),
                ("Baja_Inventario", "ID_Artículo", "Catalogo_dictamen", "ID_Articulo"),
            },
        ),
    ],
)
def test_asociacion_referencias(archivo, referencias_esperadas):
    ruta_pdf = CARPETA_PRUEBAS / archivo

    resultados = asociar_atributos(ruta_pdf)

    referencias_obtenidas = [
        (
            r["relacion_origen"],
            r["atributo_origen"],
            r["relacion_destino"],
            r["atributo_destino"],
        )
        for r in resultados
    ]

    assert len(referencias_obtenidas) == len(referencias_esperadas)
    assert set(referencias_obtenidas) == referencias_esperadas

    for referencia in resultados:
        assert referencia["estado_atributo_origen"] == "asociado"
        assert referencia["estado_atributo_destino"] == "asociado"


def test_conexiones_cuarto_esquema():
    ruta_pdf = CARPETA_PRUEBAS / "EjemploEsquema4.pdf"

    resultados = asociar_atributos(ruta_pdf)

    assert len(resultados) == 7
    assert all(r["punta_detectada"] for r in resultados)
    assert all(r["relacion_origen"] for r in resultados)
    assert all(r["relacion_destino"] for r in resultados)
