"""Pruebas de regresión básicas para M-02.

Ejecutar desde backend: python -m unittest discover -s tests -p 'test_regresion_m02.py' -v
Se espera la estructura: backend/app/m02_extraccion/ y backend/tests/diag/.
"""

from pathlib import Path
import unittest

from app.m02_extraccion.interpretador_esquema import interpretar_esquema

TESTS_DIR = Path(__file__).resolve().parent


class PruebasM02(unittest.TestCase):
    def probar_archivo(self, ruta: Path):
        self.assertTrue(ruta.is_file(), f"Falta archivo de prueba: {ruta}")
        resultado = interpretar_esquema(ruta)
        self.assertNotIn("observaciones", resultado)
        self.assertTrue(
            all(
                referencia["conexion_completa"]
                for referencia in resultado["dependencias_referenciales"]
            )
        )
        self.assertTrue(
            all(
                not referencia["conexion_completa"]
                for referencia in resultado["referencias_incompletas"]
            )
        )
        return resultado

    def test_esquemas_originales(self):
        # Ajusta los nombres si tus archivos locales tienen otro sufijo.
        originales = [
            ("EjemploEsquema2.pdf", 3, 9, 2),
            ("EjemploEsquema4.pdf", 6, 37, 7),
            ("EjemploEsquema9.pdf", 13, 45, 11),
        ]
        for archivo, relaciones, atributos, referencias in originales:
            with self.subTest(pdf=archivo):
                r = self.probar_archivo(TESTS_DIR / archivo)
                self.assertEqual(len(r["relaciones"]), relaciones)
                self.assertEqual(
                    sum(len(x["atributos"]) for x in r["relaciones"]), atributos
                )
                self.assertEqual(len(r["dependencias_referenciales"]), referencias)
                self.assertEqual(len(r["referencias_incompletas"]), 0)

    def test_diagnosticos_objetivo(self):
        for numero in range(1, 7):
            archivo = "DIAG 02.pdf" if numero == 2 else f"DIAG {numero:02d}.pdf"
            with self.subTest(pdf=archivo):
                r = self.probar_archivo(TESTS_DIR / "diag" / archivo)
                codigos = {d["codigo"] for d in r["diagnosticos"]}
                self.assertIn(f"DIAG-{numero:02d}", codigos)

    def test_referencia_incompleta_no_pasa_a_grafo(self):
        r = self.probar_archivo(TESTS_DIR / "diag" / "DIAG 03.pdf")
        self.assertEqual(len(r["dependencias_referenciales"]), 2)
        self.assertEqual(len(r["referencias_incompletas"]), 2)


if __name__ == "__main__":
    unittest.main()
