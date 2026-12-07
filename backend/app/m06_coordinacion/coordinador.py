"""M-06: coordina extracción, modelado, comparación y retroalimentación."""

import asyncio
from pathlib import Path

import networkx as nx

# M-02: Extracción
from app.m02_extraccion.interpretador_esquema import interpretar_esquema

# M-03: Representación intermedia
from app.m03_modelado.constructor_grafo import construir_grafo
from app.m03_modelado.serializador_grafo import serializar_grafo

# M-04: Comparación semántica
from app.m04_comparacion.correspondencias_candidatas import (
    generar_correspondencias_candidatas,
)
from app.m04_comparacion.correspondencias_candidatas_atributos import (
    generar_correspondencias_candidatas_atributos,
)
from app.m04_comparacion.comparacion_dependencias import comparar_dependencias
from app.m04_comparacion.consolidacion_hallazgos import consolidar_hallazgos

# M-05: Retroalimentación explicable
from app.m05_retroalimentacion.preparacion_resultados import (
    preparar_resultados,
)
from app.m05_retroalimentacion.seleccion_plantillas import (
    cargar_catalogo,
    seleccionar_plantillas,
)
from app.m05_retroalimentacion.retroalimentacion_especifica import (
    generar_retroalimentacion_especifica,
)
from app.m05_retroalimentacion.retroalimentacion_complementaria import (
    generar_retroalimentacion_complementaria,
)


def coordinar_extraccion(
    ruta_a: Path,
    ruta_b: Path,
    nombre_a: str,
    nombre_b: str,
) -> dict:
    """Ejecuta M-02 y M-03 sin ejecutar la comparación."""

    esquema_a = interpretar_esquema(ruta_a)
    esquema_b = interpretar_esquema(ruta_b)

    esquema_a["documento"] = nombre_a
    esquema_b["documento"] = nombre_b

    grafo_a = construir_grafo(esquema_a)
    grafo_b = construir_grafo(esquema_b)

    return {
        "esquemaA": esquema_a,
        "esquemaB": esquema_b,
        "grafoA": serializar_grafo(grafo_a),
        "grafoB": serializar_grafo(grafo_b),
    }


def coordinar_retroalimentacion(resultado: dict) -> dict:
    """
    Ejecuta las fases implementadas de M-05.

    Prepara los resultados, asocia plantillas y genera
    retroalimentación específica y complementaria.
    """

    # Fase 3.3.1: recepción y preparación de resultados

    preparados = preparar_resultados(resultado)

    # Fase 3.3.2: asociación de plantillas

    catalogo = cargar_catalogo()

    seleccion = seleccionar_plantillas(
        preparados,
        catalogo,
    )

    # Fase 3.3.3: generación de retroalimentación específica

    retroalimentacion = generar_retroalimentacion_especifica(seleccion)

    # Retroalimentación para SC y asociaciones inciertas

    complementaria = generar_retroalimentacion_complementaria(
        resultado,
        catalogo,
    )

    retroalimentacion["explicaciones"].extend(complementaria["explicaciones"])

    retroalimentacion["pendientes"].extend(complementaria["pendientes"])

    # Diagnósticos de integración

    print("[M-05] Clasificaciones preparadas:", len(preparados["hallazgos_preparados"]))

    print("[M-05] Plantillas asociadas:", len(seleccion["plantillas_asociadas"]))

    print("[M-05] Hallazgos sin plantilla:", len(seleccion["sin_plantilla"]))

    print("[M-05] Explicaciones generadas:", len(retroalimentacion["explicaciones"]))

    print("[M-05] Explicaciones pendientes:", len(retroalimentacion["pendientes"]))

    for pendiente in retroalimentacion["pendientes"]:
        print("[M-05] Pendiente:", pendiente)

    return retroalimentacion


def coordinar_comparacion(
    grafo_a: nx.MultiDiGraph,
    grafo_b: nx.MultiDiGraph,
) -> dict:
    """Ejecuta M-04 y M-05 después de recibir los grafos confirmados."""

    # M-04: correspondencias candidatas entre relaciones

    candidatas_relaciones = generar_correspondencias_candidatas(
        grafo_a,
        grafo_b,
        consultar_semantica=True,
    )

    # M-04: correspondencias candidatas entre atributos

    candidatas_atributos = generar_correspondencias_candidatas_atributos(
        grafo_a,
        grafo_b,
        candidatas_relaciones,
        consultar_semantica=True,
    )

    # M-04: comparación de dependencias

    evidencias = comparar_dependencias(
        grafo_a,
        grafo_b,
        candidatas_relaciones,
        candidatas_atributos,
    )

    # M-04: consolidación y clasificación

    resultado = consolidar_hallazgos(
        grafo_a,
        grafo_b,
        candidatas_relaciones,
        candidatas_atributos,
        evidencias,
    )

    # M-05: generación de retroalimentación

    resultado["retroalimentacion_especifica"] = coordinar_retroalimentacion(resultado)

    return resultado


# ============================================================
# EXTRACCIÓN CON PROGRESO
# ============================================================


async def coordinar_extraccion_progreso(
    ruta_a,
    ruta_b,
    nombre_a,
    nombre_b,
):
    """
    Ejecuta M-02 y M-03 notificando el inicio y
    la finalización de cada operación.
    """

    async def ejecutar(codigo, operacion, *args):

        yield {
            "tipo": "inicio",
            "paso": codigo,
        }

        resultado = await asyncio.to_thread(
            operacion,
            *args,
        )

        yield {
            "tipo": "completado",
            "paso": codigo,
            "_valor": resultado,
        }

    valores = {}

    # M-02: interpretación de ambos esquemas

    for codigo, funcion, argumentos, llave in (
        ("interpretar_a", interpretar_esquema, (ruta_a,), "esquemaA"),
        ("interpretar_b", interpretar_esquema, (ruta_b,), "esquemaB"),
    ):

        async for evento in ejecutar(
            codigo,
            funcion,
            *argumentos,
        ):

            if "_valor" in evento:
                valores[llave] = evento.pop("_valor")

            yield evento

    valores["esquemaA"]["documento"] = nombre_a
    valores["esquemaB"]["documento"] = nombre_b

    # M-03: construcción y serialización de grafos

    for codigo, llave, salida in (
        ("modelar_a", "esquemaA", "grafoA"),
        ("modelar_b", "esquemaB", "grafoB"),
    ):

        async for evento in ejecutar(
            codigo,
            construir_grafo,
            valores[llave],
        ):

            if "_valor" in evento:
                valores[salida] = serializar_grafo(evento.pop("_valor"))

            yield evento

    # Resultado de extracción y modelado

    yield {
        "tipo": "resultado",
        "datos": {
            "esquemaA": valores["esquemaA"],
            "esquemaB": valores["esquemaB"],
            "grafoA": valores["grafoA"],
            "grafoB": valores["grafoB"],
        },
    }


# ============================================================
# COMPARACIÓN CON PROGRESO
# ============================================================


async def coordinar_comparacion_progreso(
    grafo_a,
    grafo_b,
):
    """
    Ejecuta M-04 y M-05.

    Conserva los eventos de progreso existentes y
    devuelve los resultados junto con la retroalimentación.
    """

    # M-04: correspondencias candidatas entre relaciones

    yield {
        "tipo": "inicio",
        "paso": "candidatas_relaciones",
    }

    rel = await asyncio.to_thread(
        generar_correspondencias_candidatas,
        grafo_a,
        grafo_b,
        consultar_semantica=True,
    )

    yield {
        "tipo": "completado",
        "paso": "candidatas_relaciones",
    }

    # M-04: correspondencias candidatas entre atributos

    yield {
        "tipo": "inicio",
        "paso": "candidatas_atributos",
    }

    atr = await asyncio.to_thread(
        generar_correspondencias_candidatas_atributos,
        grafo_a,
        grafo_b,
        rel,
        consultar_semantica=True,
    )

    yield {
        "tipo": "completado",
        "paso": "candidatas_atributos",
    }

    # M-04: comparación de dependencias

    yield {
        "tipo": "inicio",
        "paso": "dependencias",
    }

    evidencias = await asyncio.to_thread(
        comparar_dependencias,
        grafo_a,
        grafo_b,
        rel,
        atr,
    )

    yield {
        "tipo": "completado",
        "paso": "dependencias",
    }

    # M-04: consolidación y clasificación

    yield {
        "tipo": "inicio",
        "paso": "consolidacion_clasificacion",
    }

    resultado = await asyncio.to_thread(
        consolidar_hallazgos,
        grafo_a,
        grafo_b,
        rel,
        atr,
        evidencias,
    )

    yield {
        "tipo": "completado",
        "paso": "consolidacion_clasificacion",
    }

    # M-05: generación de retroalimentación explicable

    retroalimentacion = await asyncio.to_thread(
        coordinar_retroalimentacion,
        resultado,
    )

    # Incorporar M-05 sin modificar los hallazgos originales de M-04

    resultado["retroalimentacion_especifica"] = retroalimentacion

    # Resultado final para el frontend

    yield {
        "tipo": "resultado",
        "datos": resultado,
    }
