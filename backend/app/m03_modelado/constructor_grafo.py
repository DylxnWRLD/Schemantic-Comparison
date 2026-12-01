from pathlib import Path
from collections import defaultdict
import networkx as nx

from app.m02_extraccion.interpretador_esquema import interpretar_esquema


# 1. IDENTIFICADORES
def id_relacion(pagina: int, nombre: str) -> str:
    return f"p{pagina}:{nombre}"


def id_atributo(pagina: int, relacion: str, atributo: str) -> str:
    return f"{id_relacion(pagina, relacion)}.{atributo}"


# 2. DIAGNÓSTICOS
def crear_diagnostico(
    codigo: str,
    nivel: str,
    alcance: dict,
    descripcion: str,
) -> dict:
    """
    Representa d = (Codigo, Nivel, Alcance, Desc).
    """
    return {
        "codigo": codigo,
        "nivel": nivel,
        "alcance": alcance,
        "descripcion": descripcion,
    }


def construir_diagnosticos(esquema: dict) -> list[dict]:
    """Conserva sin reclasificar los diagnósticos de M-02 (DIAG-01 a DIAG-06)."""
    return [
        {
            **diagnostico,
            "alcance": diagnostico.get("alcance", {}).copy(),
        }
        for diagnostico in esquema.get("diagnosticos", [])
    ]


# 3. CONSTRUCCIÓN DEL GRAFO PRINCIPAL
def construir_grafo(esquema: dict) -> nx.MultiDiGraph:
    """
    Construye G = (V, E, L_V, L_E).

    V = V_R ∪ V_A
    E = E_per ∪ E_ref

    Los diagnósticos se conservan como información
    complementaria, sin convertirlos en vértices.
    """

    grafo = nx.MultiDiGraph()

    # Información general.
    grafo.graph["documento"] = esquema["documento"]
    grafo.graph["diagnosticos"] = construir_diagnosticos(esquema)
    grafo.graph["referencias_incompletas"] = [
        {
            **referencia,
            "evidencia": referencia.get("evidencia", {}).copy(),
        }
        for referencia in esquema.get("referencias_incompletas", [])
    ]
    grafo.graph["referencias_no_modeladas"] = []

    # 3.1. Vértices de relaciones y atributos
    for relacion in esquema["relaciones"]:

        nombre = relacion["nombre"]
        pagina = relacion["pagina"]

        identificador_relacion = id_relacion(pagina, nombre)

        if grafo.has_node(identificador_relacion):
            raise ValueError(f"Relación duplicada: {identificador_relacion}")

        grafo.add_node(
            identificador_relacion,
            tipo="relacion",
            nombre=nombre,
            pagina=pagina,
            llave_primaria=relacion["llave_primaria"].copy(),
            coordenadas=relacion.get("coordenadas"),
        )

        for atributo in relacion["atributos"]:

            nombre_atributo = atributo["nombre"]

            identificador_atributo = id_atributo(pagina, nombre, nombre_atributo)

            if grafo.has_node(identificador_atributo):
                raise ValueError(f"Atributo duplicado: {identificador_atributo}")

            grafo.add_node(
                identificador_atributo,
                tipo="atributo",
                nombre=nombre_atributo,
                relacion=identificador_relacion,
                pagina=pagina,
                es_pk=atributo["es_pk"],
                es_fk=atributo["es_fk"],
                es_cursiva=atributo.get("es_cursiva", False),
                estado_fk=atributo.get("estado_fk", "sin_evidencia_suficiente"),
            )

            # 3.2. Arista de pertenencia
            grafo.add_edge(
                identificador_relacion,
                identificador_atributo,
                tipo="pertenencia",
            )

    # 3.3. Aristas de dependencias referenciales confirmadas por M-02.
    # Las marcas FK/PK se diagnostican en M-02 y no impiden modelar una
    # conexión geométrica completa. DIAG-07 se reserva para errores en M-03.
    for referencia in esquema["dependencias_referenciales"]:
        pagina = referencia["pagina"]
        relacion_origen = referencia.get("relacion_origen")
        atributo_origen = referencia.get("atributo_origen")
        relacion_destino = referencia.get("relacion_destino")
        atributo_destino = referencia.get("atributo_destino")

        origen = (
            id_atributo(pagina, relacion_origen, atributo_origen)
            if relacion_origen is not None and atributo_origen is not None
            else None
        )
        destino = (
            id_atributo(pagina, relacion_destino, atributo_destino)
            if relacion_destino is not None and atributo_destino is not None
            else None
        )

        errores = []
        if not referencia.get("conexion_completa", False):
            errores.append("La conexión no está completa.")
        if origen is None or not grafo.has_node(origen):
            errores.append("No existe el atributo de origen en el grafo.")
        if destino is None or not grafo.has_node(destino):
            errores.append("No existe el atributo de destino en el grafo.")

        # Evita modelar una arista hacia un vértice incorrecto si la entrada
        # no señala dos atributos de relaciones existentes.
        if not errores:
            if grafo.nodes[origen].get("tipo") != "atributo":
                errores.append("El origen no es un vértice de atributo.")
            if grafo.nodes[destino].get("tipo") != "atributo":
                errores.append("El destino no es un vértice de atributo.")

        if errores:
            grafo.graph["referencias_no_modeladas"].append(
                {**referencia, "evidencia": referencia.get("evidencia", {}).copy()}
            )
            grafo.graph["diagnosticos"].append(
                crear_diagnostico(
                    codigo="DIAG-07",
                    nivel="advertencia",
                    alcance={
                        "componente": "REF",
                        "pagina": pagina,
                        "relacion_origen": relacion_origen,
                        "atributo_origen": atributo_origen,
                        "relacion_destino": relacion_destino,
                        "atributo_destino": atributo_destino,
                    },
                    descripcion=" ".join(errores),
                )
            )
            continue

        grafo.add_edge(
            origen,
            destino,
            tipo="dependencia_referencial",
            pagina=pagina,
            evidencia=referencia.get("evidencia", {}).copy(),
        )

    # 3.4. Información derivada
    grafo.graph["referencias_compuestas_candidatas"] = (
        identificar_referencias_compuestas(grafo)
    )

    grafo.graph["dependencias_funcionales_observables"] = (
        obtener_dependencias_funcionales(grafo)
    )
    return grafo


# 4. REFERENCIAS COMPUESTAS CANDIDATAS
def identificar_referencias_compuestas(
    grafo: nx.MultiDiGraph,
) -> list[dict]:
    """
    Identifica agrupaciones candidatas de referencias
    hacia los componentes de una llave primaria compuesta.

    No confirma automáticamente que constituyan
    una única llave foránea compuesta.
    """

    candidatas = []

    relaciones = [
        (identificador, datos)
        for identificador, datos in grafo.nodes(data=True)
        if datos["tipo"] == "relacion"
    ]

    for destino_relacion, datos_destino in relaciones:

        llave_primaria = datos_destino["llave_primaria"]

        if len(llave_primaria) < 2:
            continue

        referencias_por_origen = defaultdict(list)

        for origen, destino, clave, datos in grafo.edges(keys=True, data=True):

            if datos["tipo"] != "dependencia_referencial":
                continue

            if grafo.nodes[destino]["relacion"] != destino_relacion:
                continue

            origen_relacion = grafo.nodes[origen]["relacion"]

            referencias_por_origen[origen_relacion].append(
                {
                    "atributo_origen": grafo.nodes[origen]["nombre"],
                    "atributo_destino": grafo.nodes[destino]["nombre"],
                    "arista": clave,
                }
            )

        for origen_relacion, conexiones in referencias_por_origen.items():

            pares = defaultdict(list)

            for conexion in conexiones:
                atributo_destino = conexion["atributo_destino"]

                if atributo_destino in llave_primaria:
                    pares[atributo_destino].append(conexion)

            # Exactamente una asociación por componente de PK.
            if any(len(pares[atributo]) != 1 for atributo in llave_primaria):
                continue

            componentes = [pares[atributo][0] for atributo in llave_primaria]

            atributos_origen = [
                componente["atributo_origen"] for componente in componentes
            ]

            if len(set(atributos_origen)) != len(atributos_origen):
                continue

            candidatas.append(
                {
                    "relacion_origen": origen_relacion,
                    "relacion_destino": destino_relacion,
                    "atributos_origen": atributos_origen,
                    "atributos_destino": llave_primaria.copy(),
                    "componentes": componentes,
                    "estado": "candidata",
                }
            )
    return candidatas


# 5. DEPENDENCIAS FUNCIONALES OBSERVABLES
def obtener_dependencias_funcionales(
    grafo: nx.MultiDiGraph,
) -> list[dict]:
    """
    Obtiene F_obs a partir de las llaves primarias.
    K_i -> A_i \\ K_i
    """

    dependencias = []

    for identificador, datos in grafo.nodes(data=True):

        if datos["tipo"] != "relacion":
            continue

        llave_primaria = datos["llave_primaria"]

        atributos = [
            grafo.nodes[sucesor]["nombre"]
            for sucesor in grafo.successors(identificador)
            if grafo.nodes[sucesor]["tipo"] == "atributo"
        ]

        no_llave = [
            atributo for atributo in atributos if atributo not in llave_primaria
        ]

        if not llave_primaria or not no_llave:
            continue

        dependencias.append(
            {
                "relacion": identificador,
                "determinante": llave_primaria.copy(),
                "determinado": no_llave,
                "fundamento": "llave_primaria",
            }
        )
    return dependencias


# 6. PROYECCIÓN ENTRE RELACIONES
def construir_proyeccion(
    grafo: nx.MultiDiGraph,
) -> nx.MultiDiGraph:
    """
    Construye G_R = (V_R, E_ref^R).
    La proyección conserva la dirección de las referencias.
    """

    proyeccion = nx.MultiDiGraph()

    proyeccion.graph["documento"] = grafo.graph["documento"]

    # Conservar únicamente las relaciones.
    for identificador, datos in grafo.nodes(data=True):

        if datos["tipo"] == "relacion":
            proyeccion.add_node(
                identificador,
                **datos.copy(),
            )

    # Proyectar referencias entre atributos.
    for origen, destino, datos in grafo.edges(data=True):

        if datos["tipo"] != "dependencia_referencial":
            continue

        relacion_origen = grafo.nodes[origen]["relacion"]
        relacion_destino = grafo.nodes[destino]["relacion"]

        proyeccion.add_edge(
            relacion_origen,
            relacion_destino,
            tipo="dependencia_referencial",
            atributo_origen=grafo.nodes[origen]["nombre"],
            atributo_destino=grafo.nodes[destino]["nombre"],
        )

    return proyeccion


# PRUEBA DEL MÓDULO
if __name__ == "__main__":

    raiz_backend = Path(__file__).resolve().parents[2]
    # Cambia únicamente el nombre del PDF para realizar las pruebas.
    archivo_pdf = "EjemploEsquema2.pdf"
    ruta_pdf = raiz_backend / "tests" / archivo_pdf

    esquema = interpretar_esquema(ruta_pdf)
    grafo = construir_grafo(esquema)
    proyeccion = construir_proyeccion(grafo)

    print("\n--- GRAFO PRINCIPAL ---")
    print("Documento:", grafo.graph["documento"])
    print("Vértices:", grafo.number_of_nodes())
    print("Aristas:", grafo.number_of_edges())

    relaciones = [n for n, d in grafo.nodes(data=True) if d["tipo"] == "relacion"]

    atributos = [n for n, d in grafo.nodes(data=True) if d["tipo"] == "atributo"]

    print("Relaciones:", len(relaciones))
    print("Atributos:", len(atributos))

    print("\n--- VÉRTICES ---")
    for identificador, datos in grafo.nodes(data=True):
        print(identificador, "|", datos["tipo"])

    print("\n--- PARTICIPACIÓN EN LLAVES (M-03) ---")
    for identificador, datos in grafo.nodes(data=True):
        if datos["tipo"] != "atributo":
            continue
        print(
            f"{identificador} | "
            f"PK={datos['es_pk']} | "
            f"FK={datos['es_fk']} | "
            f"cursiva={datos['es_cursiva']} | "
            f"estado_fk={datos['estado_fk']}"
        )

    print("\n--- ARISTAS ---")
    for origen, destino, datos in grafo.edges(data=True):
        print(origen, "→", destino, "|", datos["tipo"])

    print("\n--- DIAGNÓSTICOS ---")
    for diagnostico in grafo.graph["diagnosticos"]:
        print(diagnostico)

    print("\n--- REFERENCIAS COMPUESTAS CANDIDATAS ---")
    for referencia in grafo.graph["referencias_compuestas_candidatas"]:
        print(
            referencia["relacion_origen"],
            referencia["atributos_origen"],
            "→",
            referencia["relacion_destino"],
            referencia["atributos_destino"],
        )

    print("\n--- DEPENDENCIAS FUNCIONALES OBSERVABLES ---")
    for dependencia in grafo.graph["dependencias_funcionales_observables"]:
        print(
            dependencia["relacion"],
            dependencia["determinante"],
            "→",
            dependencia["determinado"],
        )

    print("\n--- PROYECCIÓN ENTRE RELACIONES ---")
    print("Relaciones:", proyeccion.number_of_nodes())
    print("Referencias:", proyeccion.number_of_edges())

    for origen, destino in proyeccion.edges():
        print(origen, "→", destino)
