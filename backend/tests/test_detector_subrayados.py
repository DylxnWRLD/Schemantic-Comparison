
from pathlib import Path
from collections import Counter

import pytest

from app.m02_extraccion.detector_subrayados import (
    detectar_subrayados,
)


CARPETA_PRUEBAS = Path(__file__).resolve().parent


@pytest.mark.parametrize(
    "archivo, esperados",
    [
        (
            "EjemploEsquema.pdf",
            {
                "correo": 1,
                "id_curso": 2,
                "correo_estudiante": 1,
            },
        ),
        (
            "EjemploEsquema2.pdf",
            {
                "id_alumno": 1,
                "id_materia": 1,
                "id_cursado": 1,
            },
        ),
        (
            "EjemploEsquema3.pdf",
            {
                "id_baja": 1,
                "Numero_Inventario": 1,
                "ID_Articulo": 1,
                "id_prestamo": 2,
                "numero_inventario": 1,
            },
        ),
    ],
)
def test_detector_subrayados(archivo, esperados):
    ruta_pdf = CARPETA_PRUEBAS / archivo

    resultados = detectar_subrayados(ruta_pdf)

    encontrados = Counter(
        elemento["texto"]
        for elemento in resultados
        if elemento["esta_subrayado"]
    )

    assert encontrados == Counter(esperados)
