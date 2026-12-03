"""
M-06: Coordinación del procesamiento.

Coordina:
    M-02: Extracción e interpretación.
    M-03: Modelado mediante grafos.
    M-04: Comparación semántica.

No modifica los resultados producidos por los módulos.
"""

from pathlib import Path

# M-02: Extracción
from app.m02_extraccion.interpretador_esquema import (
    interpretar_esquema,
)

# M-03: Modelado
from app.m03_modelado.constructor_grafo import (
    construir_grafo,
)

from app.m03_modelado.serializador_grafo import (
    serializar_grafo,
)

# M-04: Correspondencias candidatas entre relaciones
from app.m04_comparacion.correspondencias_candidatas import (
    generar_correspondencias_candidatas,
)

# M-04: Correspondencias candidatas entre atributos
from app.m04_comparacion.correspondencias_candidatas_atributos import (
    generar_correspondencias_candidatas_atributos,
)

# M-04: Comparación de dependencias
from app.m04_comparacion.comparacion_dependencias import (
    comparar_dependencias,
)

# M-04: Consolidación y clasificación de hallazgos
from app.m04_comparacion.consolidacion_hallazgos import (
    consolidar_hallazgos,
)


def coordinar_extraccion(
    ruta_a: Path,
    ruta_b: Path,
    nombre_a: str,
    nombre_b: str,
) -> dict:
    """
    Coordina el procesamiento de dos esquemas relacionales.

    Devuelve:
        - Resultados individuales de extracción.
        - Representaciones JSON auxiliares de los grafos.
        - Resultados de comparación de M-04.
    """

    # --------------------------------------------------
    # 1. M-02: EXTRAER E INTERPRETAR AMBOS ESQUEMAS
    # --------------------------------------------------

    esquema_a = interpretar_esquema(ruta_a)
    esquema_b = interpretar_esquema(ruta_b)

    # Mantener los nombres originales de los documentos.
    esquema_a["documento"] = nombre_a
    esquema_b["documento"] = nombre_b

    # --------------------------------------------------
    # 2. M-03: CONSTRUIR LOS GRAFOS PRINCIPALES
    # --------------------------------------------------

    grafo_a = construir_grafo(esquema_a)
    grafo_b = construir_grafo(esquema_b)

    # --------------------------------------------------
    # 3. M-04: CANDIDATAS ENTRE RELACIONES
    # --------------------------------------------------

    candidatas_relaciones = generar_correspondencias_candidatas(
        grafo_a,
        grafo_b,
        consultar_semantica=True,
    )

    # --------------------------------------------------
    # 4. M-04: CANDIDATAS ENTRE ATRIBUTOS
    # --------------------------------------------------

    candidatas_atributos = generar_correspondencias_candidatas_atributos(
        grafo_a,
        grafo_b,
        candidatas_relaciones,
        consultar_semantica=True,
    )

    # --------------------------------------------------
    # 5. M-04: COMPARACIÓN DE DEPENDENCIAS
    # --------------------------------------------------

    evidencias_dependencias = comparar_dependencias(
        grafo_a,
        grafo_b,
        candidatas_relaciones,
        candidatas_atributos,
    )

    # --------------------------------------------------
    # 6. M-04: CONSOLIDACIÓN DE HALLAZGOS
    # --------------------------------------------------

    # Esta función también aplica la taxonomía
    # mediante clasificar_resultados().

    resultado_comparacion = consolidar_hallazgos(
        grafo_a,
        grafo_b,
        candidatas_relaciones,
        candidatas_atributos,
        evidencias_dependencias,
    )

    # --------------------------------------------------
    # 7. M-03: GENERAR JSON AUXILIAR PARA REACT
    # --------------------------------------------------

    grafo_a_json = serializar_grafo(grafo_a)
    grafo_b_json = serializar_grafo(grafo_b)

    # --------------------------------------------------
    # 8. DEVOLVER LOS RESULTADOS
    # --------------------------------------------------

    return {
        "esquemaA": esquema_a,
        "esquemaB": esquema_b,
        "grafoA": grafo_a_json,
        "grafoB": grafo_b_json,
        "comparacion": resultado_comparacion,
    }
