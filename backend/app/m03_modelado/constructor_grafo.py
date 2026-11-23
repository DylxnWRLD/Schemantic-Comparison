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
    """
    Organiza las observaciones producidas por M-02.
    """

    diagnosticos = []

    for observacion in esquema.get("observaciones", []):
        tipo = observacion.get("tipo", "observacion")

        if tipo == "fk_sin_referencia":
            codigo = "FK_SIN_REFERENCIA"
            nivel = "advertencia"
        elif tipo == "referencia":
            codigo = "REFERENCIA_OBSERVADA"
            nivel = "advertencia"
        else:
            codigo = "OBSERVACION_INTERPRETACION"
            nivel = "informativo"

        alcance = {
            clave: observacion[clave]
            for clave in (
                "pagina",
                "relacion",
                "atributo",
                "relacion_origen",
                "atributo_origen",
            )
            if clave in observacion
        }

        diagnosticos.append(
            crear_diagnostico(
                codigo,
                nivel,
                alcance,
                observacion.get("descripcion", ""),
            )
        )

    return diagnosticos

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
    grafo.graph["observaciones"] = [
        obs.copy() for obs in esquema.get("observaciones", [])
    ]
    grafo.graph["diagnosticos"] = construir_diagnosticos(esquema)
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
            )

            # 3.2. Arista de pertenencia
            grafo.add_edge(
                identificador_relacion,
                identificador_atributo,
                tipo="pertenencia",
            )

    # 3.3. Aristas de dependencias referenciales
    for referencia in esquema["dependencias_referenciales"]:

        pagina = referencia["pagina"]

        origen = id_atributo(
            pagina,
            referencia["relacion_origen"],
            referencia["atributo_origen"] or "",
        )

        destino = id_atributo(
            pagina,
            referencia["relacion_destino"],
            referencia["atributo_destino"] or "",
        )

        errores = []

        if not referencia["conexion_completa"]:
            errores.append("La conexión no está completa.")

        if not grafo.has_node(origen):
            errores.append("No existe el atributo de origen.")

        if not grafo.has_node(destino):
            errores.append("No existe el atributo de destino.")

        if not errores and not grafo.nodes[origen]["es_fk"]:
            errores.append("El atributo de origen no está identificado como FK.")

        if errores:

            grafo.graph["referencias_no_modeladas"].append(referencia.copy())

            grafo.graph["diagnosticos"].append(
                crear_diagnostico(
                    codigo="REFERENCIA_NO_MODELADA",
                    nivel="advertencia",
                    alcance={
                        "pagina": pagina,
                        "relacion_origen": referencia["relacion_origen"],
                        "atributo_origen": referencia["atributo_origen"],
                        "relacion_destino": referencia["relacion_destino"],
                        "atributo_destino": referencia["atributo_destino"],
                    },
                    descripcion=" ".join(errores),
                )
            )
            continue

        # Se conserva una advertencia si el destino no es PK.
        if not grafo.nodes[destino]["es_pk"]:

            grafo.graph["diagnosticos"].append(
                crear_diagnostico(
                    codigo="DESTINO_NO_PK",
                    nivel="advertencia",
                    alcance={
                        "pagina": pagina,
                        "atributo": destino,
                    },
                    descripcion=(
                        "El atributo referenciado no está "
                        "identificado como parte de una llave primaria."
                    ),
                )
            )
        grafo.add_edge(
            origen,
            destino,
            tipo="dependencia_referencial",
            pagina=pagina,
            evidencia=referencia["evidencia"].copy(),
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
    ruta_pdf = raiz_backend / "tests" / "EjemploEsquema9.pdf"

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
