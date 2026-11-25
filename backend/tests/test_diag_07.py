import unittest
from pathlib import Path
from copy import deepcopy

from app.m02_extraccion.interpretador_esquema import interpretar_esquema
from app.m03_modelado.constructor_grafo import construir_grafo

BACKEND = Path(__file__).resolve().parents[1]
RUTA_PDF = BACKEND / "tests" / "EjemploEsquema4.pdf"


class PruebaDiagnostico07(unittest.TestCase):

    def test_referencia_no_incorporada(self):

        # 1. Interpretar un esquema válido.
        esquema = interpretar_esquema(RUTA_PDF)

        self.assertTrue(
            esquema["dependencias_referenciales"],
            "El esquema no contiene referencias completas.",
        )

        # 2. Crear una copia para no modificar el original.
        esquema_prueba = deepcopy(esquema)

        # 3. Alterar una referencia temporalmente.
        referencia = esquema_prueba["dependencias_referenciales"][0]

        referencia["relacion_destino"] = "RELACION_INEXISTENTE"

        # 4. Construir el grafo con los datos alterados.
        grafo = construir_grafo(esquema_prueba)

        # 5. Recuperar los diagnósticos.
        diagnosticos = grafo.graph["diagnosticos"]

        diag_07 = [
            diagnostico
            for diagnostico in diagnosticos
            if diagnostico["codigo"] == "DIAG-07"
        ]

        # 6. Verificar que se genera DIAG-07.
        self.assertEqual(len(diag_07), 1, "Se esperaba exactamente un DIAG-07.")

        # 7. Verificar que la referencia no se incorporó.
        self.assertEqual(len(grafo.graph["referencias_no_modeladas"]), 1)

        print("\n--- RESULTADO DIAG-07 ---")
        print(diag_07[0])

        print("\nReferencias no modeladas:")
        print(grafo.graph["referencias_no_modeladas"])


if __name__ == "__main__":
    unittest.main()
