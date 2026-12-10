 # Inicialmente, se usó este módulo para probar la visualización del grafo de M-03.
 # Actualmente, la visualización se realiza en M-01, por lo que este módulo se mantiene solo como referencia.

# from pathlib import Path
# from collections import defaultdict
# import math

# import networkx as nx
# import matplotlib.pyplot as plt
# from matplotlib.patches import Rectangle, FancyArrowPatch
# from matplotlib.lines import Line2D


# def visualizar_grafo(grafo: nx.MultiDiGraph) -> None:
#     """
#     Visualiza un grafo dirigido etiquetado mediante bloques
#     de relaciones y filas de atributos.

#     No modifica la estructura del grafo original.
#     """

#     relaciones = [
#         (nodo, datos)
#         for nodo, datos in grafo.nodes(data=True)
#         if datos.get("tipo") == "relacion"
#     ]

#     if not relaciones:
#         print("El grafo no contiene relaciones.")
#         return

#     # ---------------------------------------------------------
#     # 1. CONFIGURACIÓN VISUAL
#     # ---------------------------------------------------------

#     ANCHO_BLOQUE = 5.8
#     ALTO_ENCABEZADO = 0.75
#     ALTO_ATRIBUTO = 0.52

#     ESPACIO_HORIZONTAL = 3.5
#     ESPACIO_VERTICAL = 2.5

#     COLUMNAS = min(3, len(relaciones))

#     COLOR_ENCABEZADO = "#DCEBFA"
#     COLOR_BORDE = "#0068B7"
#     COLOR_ATRIBUTO = "#E6F2EB"
#     COLOR_REFERENCIA = "#D35400"

#     # ---------------------------------------------------------
#     # 2. AGRUPAR ATRIBUTOS POR RELACIÓN
#     # ---------------------------------------------------------

#     atributos_por_relacion = defaultdict(list)

#     for origen, destino, datos in grafo.edges(data=True):

#         if datos.get("tipo") != "pertenencia":
#             continue

#         if grafo.nodes[destino].get("tipo") != "atributo":
#             continue

#         atributos_por_relacion[origen].append(destino)

#     # ---------------------------------------------------------
#     # 3. CALCULAR POSICIONES DE LOS BLOQUES
#     # ---------------------------------------------------------

#     posiciones_atributos = {}
#     posiciones_relaciones = {}
#     bloques = {}

#     filas = math.ceil(len(relaciones) / COLUMNAS)

#     # Cada fila de bloques tiene una altura determinada
#     # por la relación que contiene más atributos.
#     alturas_filas = []

#     for fila in range(filas):

#         inicio = fila * COLUMNAS
#         fin = inicio + COLUMNAS

#         relaciones_fila = relaciones[inicio:fin]

#         max_atributos = max(
#             len(atributos_por_relacion[identificador])
#             for identificador, _ in relaciones_fila
#         )

#         altura = ALTO_ENCABEZADO + max_atributos * ALTO_ATRIBUTO

#         alturas_filas.append(altura)

#     desplazamiento_y = 0

#     for fila in range(filas):

#         for columna in range(COLUMNAS):

#             indice = fila * COLUMNAS + columna

#             if indice >= len(relaciones):
#                 break

#             identificador, datos = relaciones[indice]

#             x = columna * (ANCHO_BLOQUE + ESPACIO_HORIZONTAL)

#             y = -desplazamiento_y

#             atributos = atributos_por_relacion[identificador]

#             altura_bloque = ALTO_ENCABEZADO + len(atributos) * ALTO_ATRIBUTO

#             bloques[identificador] = {
#                 "x": x,
#                 "y": y,
#                 "ancho": ANCHO_BLOQUE,
#                 "alto": altura_bloque,
#             }

#             posiciones_relaciones[identificador] = (
#                 x + ANCHO_BLOQUE / 2,
#                 y - ALTO_ENCABEZADO / 2,
#             )

#             for i, atributo in enumerate(atributos):

#                 centro_y = y - ALTO_ENCABEZADO - (i + 0.5) * ALTO_ATRIBUTO

#                 posiciones_atributos[atributo] = (
#                     x + ANCHO_BLOQUE / 2,
#                     centro_y,
#                 )

#         desplazamiento_y += alturas_filas[fila] + ESPACIO_VERTICAL

#     # ---------------------------------------------------------
#     # 4. CREAR FIGURA
#     # ---------------------------------------------------------

#     ancho_figura = max(14, COLUMNAS * 6.5)
#     alto_figura = max(8, desplazamiento_y * 0.85)

#     fig, ax = plt.subplots(figsize=(ancho_figura, alto_figura))

#     # ---------------------------------------------------------
#     # 5. DIBUJAR BLOQUES Y ATRIBUTOS
#     # ---------------------------------------------------------

#     for identificador, datos in relaciones:

#         bloque = bloques[identificador]

#         x = bloque["x"]
#         y = bloque["y"]
#         ancho = bloque["ancho"]
#         alto = bloque["alto"]

#         # Encabezado de la relación.
#         encabezado = Rectangle(
#             (x, y - ALTO_ENCABEZADO),
#             ancho,
#             ALTO_ENCABEZADO,
#             facecolor=COLOR_ENCABEZADO,
#             edgecolor=COLOR_BORDE,
#             linewidth=1.6,
#             zorder=3,
#         )

#         ax.add_patch(encabezado)

#         ax.text(
#             x + ancho / 2,
#             y - ALTO_ENCABEZADO / 2,
#             datos["nombre"],
#             ha="center",
#             va="center",
#             fontsize=10,
#             fontweight="bold",
#             color="#173B57",
#             zorder=4,
#         )

#         # Filas de atributos.
#         for i, atributo in enumerate(atributos_por_relacion[identificador]):

#             datos_atributo = grafo.nodes[atributo]

#             y_atributo = y - ALTO_ENCABEZADO - (i + 1) * ALTO_ATRIBUTO

#             rectangulo = Rectangle(
#                 (x, y_atributo),
#                 ancho,
#                 ALTO_ATRIBUTO,
#                 facecolor=(COLOR_ATRIBUTO if i % 2 == 0 else "#FFFFFF"),
#                 edgecolor="#B7CFC2",
#                 linewidth=0.8,
#                 zorder=3,
#             )

#             ax.add_patch(rectangulo)

#             nombre = datos_atributo["nombre"]

#             marcas = []

#             if datos_atributo.get("es_pk"):
#                 marcas.append("PK")

#             if datos_atributo.get("es_fk"):
#                 marcas.append("FK")

#             if marcas:
#                 nombre += " (" + ", ".join(marcas) + ")"

#             ax.text(
#                 x + 0.18,
#                 y_atributo + ALTO_ATRIBUTO / 2,
#                 nombre,
#                 ha="left",
#                 va="center",
#                 fontsize=9,
#                 color="#24533A",
#                 zorder=4,
#             )

#     # ---------------------------------------------------------
#     # 6. DIBUJAR DEPENDENCIAS REFERENCIALES
#     # ---------------------------------------------------------

#     referencias = [
#         (origen, destino)
#         for origen, destino, datos in grafo.edges(data=True)
#         if datos.get("tipo") == "dependencia_referencial"
#     ]

#     for origen, destino in referencias:

#         if origen not in posiciones_atributos or destino not in posiciones_atributos:
#             continue

#         x1, y1 = posiciones_atributos[origen]
#         x2, y2 = posiciones_atributos[destino]

#         relacion_origen = grafo.nodes[origen]["relacion"]
#         relacion_destino = grafo.nodes[destino]["relacion"]

#         bloque_origen = bloques[relacion_origen]
#         bloque_destino = bloques[relacion_destino]

#         # Seleccionar el lado de salida de cada bloque.
#         if x1 < x2:

#             inicio = (
#                 bloque_origen["x"] + ANCHO_BLOQUE,
#                 y1,
#             )

#             fin = (
#                 bloque_destino["x"],
#                 y2,
#             )

#             curvatura = 0.15

#         elif x1 > x2:

#             inicio = (
#                 bloque_origen["x"],
#                 y1,
#             )

#             fin = (
#                 bloque_destino["x"] + ANCHO_BLOQUE,
#                 y2,
#             )

#             curvatura = -0.15

#         else:
#             # Conexiones entre bloques de una misma columna.
#             inicio = (
#                 bloque_origen["x"] + ANCHO_BLOQUE,
#                 y1,
#             )

#             fin = (
#                 bloque_destino["x"] + ANCHO_BLOQUE,
#                 y2,
#             )

#             curvatura = 0.45

#         flecha = FancyArrowPatch(
#             inicio,
#             fin,
#             arrowstyle="-|>",
#             mutation_scale=16,
#             linewidth=1.8,
#             linestyle="--",
#             color=COLOR_REFERENCIA,
#             connectionstyle=f"arc3,rad={curvatura}",
#             zorder=2,
#         )

#         ax.add_patch(flecha)

#     # ---------------------------------------------------------
#     # 7. CONFIGURAR PRESENTACIÓN
#     # ---------------------------------------------------------

#     leyenda = [
#         Line2D(
#             [0],
#             [0],
#             color=COLOR_REFERENCIA,
#             linewidth=2,
#             linestyle="--",
#             label="Dependencia referencial (FK → PK)",
#         )
#     ]

#     ax.legend(
#         handles=leyenda,
#         loc="upper right",
#         fontsize=10,
#     )

#     ax.set_title(
#         "Grafo dirigido etiquetado del esquema relacional",
#         fontsize=15,
#         fontweight="bold",
#         pad=25,
#     )

#     ancho_total = COLUMNAS * ANCHO_BLOQUE + (COLUMNAS - 1) * ESPACIO_HORIZONTAL

#     ax.set_xlim(-1.5, ancho_total + 1.5)
#     ax.set_ylim(-desplazamiento_y - 1, 2)

#     ax.set_aspect("equal")
#     ax.axis("off")

#     plt.tight_layout()
#     plt.show()


# if __name__ == "__main__":

#     from app.m02_extraccion.interpretador_esquema import interpretar_esquema

#     from app.m03_modelado.constructor_grafo import construir_grafo

#     raiz_backend = Path(__file__).resolve().parents[2]

#     ruta_pdf = raiz_backend / "tests" / "EjemploEsquema9.pdf"

#     esquema = interpretar_esquema(ruta_pdf)
#     grafo = construir_grafo(esquema)

#     visualizar_grafo(grafo)
