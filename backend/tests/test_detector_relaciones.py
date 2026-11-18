from pathlib import Path

import pytest

from app.m02_extraccion.detector_relaciones import detectar_relaciones

CARPETA_PRUEBAS = Path(__file__).resolve().parent


@pytest.mark.parametrize(
    "archivo, esperados",
    [
        (
            "EjemploEsquema.pdf",
            {
                "ESTUDIANTE": (2, ["correo"]),
                "CURSO": (2, ["id_curso"]),
                "INSCRIPCIÓN": (
                    3,
                    ["correo_estudiante", "id_curso"],
                ),
            },
        ),
        (
            "EjemploEsquema2.pdf",
            {
                "ALUMNO": (3, ["id_alumno"]),
                "MATERIA": (2, ["id_materia"]),
                "CURSADO": (4, ["id_cursado"]),
            },
        ),
        (
            "EjemploEsquema3.pdf",
            {
                "Detalle_prestamo": (
                    3,
                    ["id_prestamo", "numero_inventario"],
                ),
                "Equipo_Inventario": (
                    9,
                    ["Numero_Inventario"],
                ),
                "Baja_Inventario": (8, ["id_baja"]),
                "Prestamo": (8, ["id_prestamo"]),
                "Catalogo_dictamen": (
                    2,
                    ["ID_Articulo"],
                ),
            },
        ),
    ],
)
def test_detector_relaciones(archivo, esperados):
    ruta_pdf = CARPETA_PRUEBAS / archivo

    relaciones = detectar_relaciones(ruta_pdf)

    # Verificar cantidad y nombres de relaciones
    encontrados = {r["nombre"]: r for r in relaciones}

    assert len(relaciones) == len(esperados)
    assert set(encontrados) == set(esperados)

    # Verificar atributos y llaves primarias
    for nombre, (cantidad, pk) in esperados.items():
        relacion = encontrados[nombre]

        assert len(relacion["atributos"]) == cantidad
        assert set(relacion["llave_primaria"]) == set(pk)
