"""Endpoint de comparación para grafos confirmados en la interfaz."""
import logging

import networkx as nx
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel

from app.m06_coordinacion.coordinador import coordinar_comparacion
from app.m05_retroalimentacion.preparacion_resultados import preparar_resultados

router = APIRouter(prefix="/api", tags=["Comparación"])
logger = logging.getLogger(__name__)

class SolicitudComparacion(BaseModel):
    grafoA: dict
    grafoB: dict

def restaurar_grafo(datos: dict) -> nx.MultiDiGraph:
    """Verifica la estructura básica del JSON auxiliar y restaura el grafo."""
    if datos.get("directed") is not True or datos.get("multigraph") is not True:
        raise ValueError("Se requiere un grafo dirigido de tipo MultiDiGraph.")
    if not isinstance(datos.get("graph"), dict):
        raise ValueError("Faltan los metadatos del grafo.")
    if not isinstance(datos.get("nodes"), list) or not isinstance(
        datos.get("edges"), list
    ):
        raise ValueError("El grafo debe contener listas de nodos y aristas.")
    nodos = datos["nodes"]
    if len(nodos) > 10000 or len(datos["edges"]) > 30000:
        raise ValueError("El grafo supera los límites admitidos por el prototipo.")
    ids = []
    for nodo in nodos:
        if not isinstance(nodo, dict) or not isinstance(nodo.get("id"), str):
            raise ValueError("Existe un nodo sin identificador válido.")
        if nodo.get("tipo") not in {"relacion", "atributo"}:
            raise ValueError("Existe un nodo con tipo no admitido.")
        ids.append(nodo["id"])
    if len(ids) != len(set(ids)):
        raise ValueError("Existen identificadores de nodos duplicados.")
    conjunto_ids = set(ids)
    for arista in datos["edges"]:
        if (
            not isinstance(arista, dict)
            or arista.get("source") not in conjunto_ids
            or arista.get("target") not in conjunto_ids
            or arista.get("tipo") not in {"pertenencia", "dependencia_referencial"}
        ):
            raise ValueError("Existe una arista inválida o con extremos ausentes.")
    grafo = nx.node_link_graph(datos, directed=True, multigraph=True)
    if not isinstance(grafo, nx.MultiDiGraph):
        raise ValueError("El JSON no se pudo reconstruir como MultiDiGraph.")
    return grafo

@router.post("/comparar")
def comparar_esquemas(solicitud: SolicitudComparacion):
    try:
        grafo_a = restaurar_grafo(solicitud.grafoA)
        grafo_b = restaurar_grafo(solicitud.grafoB)
    except (ValueError, TypeError, KeyError) as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    try:
        return coordinar_comparacion(grafo_a, grafo_b)
    except Exception as error:
        logger.exception("Error durante la comparación de esquemas")
        raise HTTPException(
            status_code=500, detail="Ocurrió un error durante la comparación."
        ) from error

@router.post("/comparar/progreso")
async def comparar_con_progreso(solicitud: SolicitudComparacion):
    from app.m06_coordinacion.coordinador import coordinar_comparacion_progreso
    from app.api.progreso_stream import flujo_progreso

    try:
        grafo_a = restaurar_grafo(solicitud.grafoA)
        grafo_b = restaurar_grafo(solicitud.grafoB)
    except (ValueError, TypeError, KeyError) as error:
        raise HTTPException(status_code=422, detail=str(error)) from error
    return flujo_progreso(
        coordinar_comparacion_progreso(grafo_a, grafo_b),
        "Ocurrió un error durante la comparación.",
    )
