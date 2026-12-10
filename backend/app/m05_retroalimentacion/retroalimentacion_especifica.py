"""
M-05: Generación de retroalimentación específica mediante plantillas
condicionales y evidencias obtenidas en M-04, sin repetir la comparación.
"""

import re

MARCADOR = re.compile(r"\{([A-Za-z_][A-Za-z_0-9]*)\}")


def nombres_identificador(identificador):
    """Recupera relación y atributo desde un identificador de M-03."""
    if not isinstance(identificador, str) or ":" not in identificador:
        return None, None
    contenido = identificador.split(":", 1)[1]
    relacion, separador, atributo = contenido.partition(".")
    return relacion or None, atributo if separador else None


def interpretar_referencia(identificador):
    """Recupera los extremos de una dependencia referencial de M-03."""
    if not isinstance(identificador, str) or identificador.count("->") != 1:
        return None
    origen, destino = identificador.split("->", 1)
    destino = destino.rsplit("#", 1)[0]
    relacion_origen, atributo_origen = nombres_identificador(origen)
    relacion_destino, atributo_destino = nombres_identificador(destino)
    if not all((relacion_origen, atributo_origen, relacion_destino, atributo_destino)):
        return None
    return {
        "origen": relacion_origen,
        "destino": relacion_destino,
        "atributo_origen": atributo_origen,
        "atributo_destino": atributo_destino,
    }


def enumerar_espanol(partes):
    """Integra los fragmentos de retroalimentación conservando su significado."""
    if not partes:
        return ""
    if len(partes) == 1:
        return partes[0]
    return ", ".join(partes[:-1]) + " y " + partes[-1]


def cantidad(nombre_singular, nombre_plural, numero):
    """Expresa cantidades del cero al diez mediante palabras."""
    palabras = (
        "cero",
        "un",
        "dos",
        "tres",
        "cuatro",
        "cinco",
        "seis",
        "siete",
        "ocho",
        "nueve",
        "diez",
    )
    numero_texto = palabras[numero] if 0 <= numero < len(palabras) else str(numero)
    nombre = nombre_singular if numero == 1 else nombre_plural
    return f"{numero_texto} {nombre}"


def describir_rasgos(indicadores_a, indicadores_b):
    """Explica indicadores estructurales compartidos"""
    if not isinstance(indicadores_a, dict) or not isinstance(indicadores_b, dict):
        return None

    fragmentos = []
    indicadores = (
        ("cantidad_atributos", "atributo", "atributos", "contienen"),
        (
            "cantidad_pk",
            "atributo de llave primaria",
            "atributos de llave primaria",
            "tienen",
        ),
        (
            "referencias_entrantes",
            "referencia entrante",
            "referencias entrantes",
            "reciben",
        ),
        (
            "referencias_salientes",
            "referencia saliente",
            "referencias salientes",
            "realizan",
        ),
        (
            "relaciones_vecinas",
            "relación vecina",
            "relaciones vecinas",
            "se conectan con",
        ),
    )

    for campo, singular, plural, verbo in indicadores:
        a, b = indicadores_a.get(campo), indicadores_b.get(campo)
        if (
            isinstance(a, int)
            and not isinstance(a, bool)
            and a >= 0
            and isinstance(b, int)
            and not isinstance(b, bool)
            and b >= 0
            and a == b
        ):
            # Los indicadores con valor cero son observables, pero enumerarlos
            # todos puede hacer la explicación innecesariamente larga.
            if a == 0:
                continue
            fragmentos.append(f"{verbo} {cantidad(singular, plural, a)}")

    return "ambas " + enumerar_espanol(fragmentos) if fragmentos else None


def describir_evidencia_semantica(evidencia_semantica):
    """Traduce la evidencia semántica a un enunciado legible."""
    if not isinstance(evidencia_semantica, dict):
        return None
    fuente = evidencia_semantica.get("fuente")
    relacion = evidencia_semantica.get("relacion")
    tipo = evidencia_semantica.get("tipo")

    if relacion == "synset_compartido":
        detalle = (
            "el recurso léxico identifica un sentido compartido para ambos términos"
        )
    elif tipo == "equivalencia":
        detalle = (
            "el análisis léxico identifica una relación de semejanza entre los términos"
        )
    else:
        # No interpretar tipos desconocidos como sinónimos o equivalencia.
        return None

    if isinstance(fuente, str) and fuente.strip():
        detalle += f" (según {fuente})"
    return detalle


def describir_puntuacion_semantica(valor):
    """Describe la puntuación obtenida sin inferir equivalencias semánticas."""
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        return None
    return f"el análisis semántico asignó una puntuación de {valor:g} a la semejanza entre sus nombres"


def describir_patrones(evidencia):
    """Expresa en lenguaje natural los tamaños de las dependencias observadas."""
    campos = (
        "cant_determinantes_a",
        "cant_determinantes_b",
        "cant_determinados_a",
        "cant_determinados_b",
    )
    if not all(
        isinstance(evidencia.get(campo), int)
        and not isinstance(evidencia[campo], bool)
        and evidencia[campo] >= 0
        for campo in campos
    ):
        return None

    da, db = evidencia["cant_determinantes_a"], evidencia["cant_determinantes_b"]
    ta, tb = evidencia["cant_determinados_a"], evidencia["cant_determinados_b"]
    if da == db and ta == tb:
        return (
            "en ambas se observan dependencias con "
            f"{cantidad('atributo determinante', 'atributos determinantes', da)} "
            f"y {cantidad('atributo determinado', 'atributos determinados', ta)}"
        )
    return (
        "en el esquema A se observan dependencias con "
        f"{cantidad('atributo determinante', 'atributos determinantes', da)} "
        f"y {cantidad('atributo determinado', 'atributos determinados', ta)}, "
        "mientras que en el esquema B se observan dependencias con "
        f"{cantidad('atributo determinante', 'atributos determinantes', db)} "
        f"y {cantidad('atributo determinado', 'atributos determinados', tb)}"
    )


def obtener_variables(hallazgo: dict) -> dict:
    """Obtiene las variables de las plantillas a partir de las evidencias de M-04."""
    codigo = hallazgo.get("codigo")
    evidencia = hallazgo.get("evidencia") or {}
    if not isinstance(evidencia, dict):
        return {}

    relacion_a, atributo_a = nombres_identificador(hallazgo.get("elemento_a"))
    relacion_b, atributo_b = nombres_identificador(hallazgo.get("elemento_b"))
    variables = {}

    if codigo in {"CORR-01", "CORR-04"}:
        nombres = evidencia.get("nombres")
        if isinstance(nombres, (list, tuple)) and len(nombres) == 2:
            if codigo == "CORR-01":
                relacion_a, relacion_b = nombres
            else:
                atributo_a, atributo_b = nombres
    elif codigo in {"DIV-01", "DIV-02"}:
        if codigo == "DIV-01":
            relacion_a = evidencia.get("nombre_a")
            relacion_b = evidencia.get("nombre_b")
        else:
            atributo_a = evidencia.get("nombre_a")
            atributo_b = evidencia.get("nombre_b")

    for nombre, valor in (
        ("relacion_A", relacion_a),
        ("relacion_B", relacion_b),
        ("atributo_A", atributo_a),
        ("atributo_B", atributo_b),
    ):
        if isinstance(valor, str) and valor.strip():
            variables[nombre] = valor

    if codigo == "CORR-02":
        texto = describir_evidencia_semantica(evidencia.get("evidencia"))
        if texto:
            variables["evidencia_semantica"] = texto

    elif codigo == "CORR-03":
        texto = describir_rasgos(
            evidencia.get("indicadores_a"), evidencia.get("indicadores_b")
        )
        if texto:
            variables["rasgos"] = texto

    elif codigo == "CORR-05":
        texto = describir_puntuacion_semantica(evidencia.get("Psem"))
        if texto:
            variables["evidencia"] = texto

    elif codigo == "CORR-06":
        campos = ("PK_A", "FK_A", "PK_B", "FK_B")
        if all(isinstance(evidencia.get(campo), bool) for campo in campos):
            a = (evidencia["PK_A"], evidencia["FK_A"])
            b = (evidencia["PK_B"], evidencia["FK_B"])
            if a == b and any(a):
                variables["rol"] = (
                    "llave primaria y foránea"
                    if all(a)
                    else "llave primaria" if a[0] else "llave foránea"
                )

    elif codigo == "CORR-07":
        if (
            evidencia.get("criterio_previo") == "relaciones_y_atributo_origen_asociados"
            and evidencia.get("extremo_destino_asociado") is True
        ):
            referencia_a = interpretar_referencia(hallazgo.get("elemento_a"))
            referencia_b = interpretar_referencia(hallazgo.get("elemento_b"))
            if referencia_a and referencia_b:
                variables["referencia_A"] = (
                    f"{referencia_a['origen']} → {referencia_a['destino']}"
                )
                variables["referencia_B"] = (
                    f"{referencia_b['origen']} → {referencia_b['destino']}"
                )
                variables["pares_relaciones"] = (
                    f"{referencia_a['origen']}–{referencia_b['origen']} y "
                    f"{referencia_a['destino']}–{referencia_b['destino']}"
                )

    elif codigo == "CORR-08":
        texto = describir_patrones(evidencia)
        if texto:
            variables["patrones"] = texto

    elif codigo in {"DIV-14", "DIV-15"}:
        campo = (
            "determinante"
            if codigo == "DIV-14"
            else "determinado"
        )

        for lado in ("A", "B"):
            dependencia = evidencia.get(
                f"dependencia_{lado.lower()}"
            )

            if not isinstance(dependencia, dict):
                continue

            nombres = dependencia.get(campo)

            if isinstance(nombres, list) and nombres and all(
                isinstance(n, str) and n.strip()
                for n in nombres
            ):
                variables[f"{campo}_{lado}"] = (
                    "{" + ", ".join(nombres) + "}"
                )

    return variables


def generar_retroalimentacion_especifica(seleccion: dict) -> dict:
    """Completa las plantillas solo cuando sus variables están disponibles."""
    explicaciones = []
    pendientes = []

    for asociacion in seleccion["plantillas_asociadas"]:
        hallazgo = asociacion["hallazgo"]
        plantilla = asociacion["plantilla"]
        texto = plantilla.get("texto")
        requeridas = plantilla.get("variables") or []
        variables = obtener_variables(hallazgo)

        if not isinstance(texto, str) or not isinstance(requeridas, list):
            faltantes = ["estructura_de_plantilla_invalida"]
        else:
            marcadores = set(MARCADOR.findall(texto))
            faltantes = sorted((set(requeridas) | marcadores) - set(variables))

        if faltantes:
            pendientes.append(
                {
                    "codigo": hallazgo["codigo"],
                    "identificador": plantilla["identificador"],
                    "elemento_a": hallazgo.get("elemento_a"),
                    "elemento_b": hallazgo.get("elemento_b"),
                    "variables_faltantes": faltantes,
                }
            )
            continue

        explicacion = MARCADOR.sub(
            lambda coincidencia: str(variables[coincidencia.group(1)]), texto
        )
        explicaciones.append(
            {
                "codigo": hallazgo["codigo"],
                "identificador": plantilla["identificador"],
                "elemento_a": hallazgo.get("elemento_a"),
                "elemento_b": hallazgo.get("elemento_b"),
                "texto": explicacion,
                "evidencia": hallazgo.get("evidencia", {}),
                "limitacion": hallazgo.get("limitacion"),
                "estado_seleccion": asociacion.get(
                    "estado_seleccion", "asociada_por_clasificacion"
                ),
            }
        )

    return {"explicaciones": explicaciones, "pendientes": pendientes}

# # Main para pruebas rápidas
# if __name__ == "__main__":
#     import json
#     from pathlib import Path

#     ruta = Path(__file__).resolve().parent / "catalogo_plantillas.json"
#     with ruta.open("r", encoding="utf-8") as archivo:
#         catalogo = {p["clasificacion"]: p for p in json.load(archivo)["plantillas"]}

#     pruebas = [
#         {
#             "codigo": "CORR-03",
#             "elemento_a": "p1:OBRA",
#             "elemento_b": "p1:LIBRO",
#             "evidencia": {
#                 "indicadores_a": {
#                     "cantidad_atributos": 4,
#                     "cantidad_pk": 1,
#                     "referencias_entrantes": 2,
#                     "referencias_salientes": 0,
#                     "relaciones_vecinas": 2,
#                 },
#                 "indicadores_b": {
#                     "cantidad_atributos": 4,
#                     "cantidad_pk": 1,
#                     "referencias_entrantes": 2,
#                     "referencias_salientes": 0,
#                     "relaciones_vecinas": 2,
#                 },
#             },
#         },
#         {
#             "codigo": "CORR-02",
#             "elemento_a": "p1:ESCRITOR",
#             "elemento_b": "p1:AUTOR",
#             "evidencia": {
#                 "evidencia": {
#                     "tipo": "equivalencia",
#                     "relacion": "synset_compartido",
#                     "fuente": "Open Multilingual WordNet (NLTK)",
#                 }
#             },
#         },
#         {
#             "codigo": "CORR-05",
#             "elemento_a": "p1:ESCRITOR.codigo_escritor",
#             "elemento_b": "p1:AUTOR.id_autor",
#             "evidencia": {"Psem": 1.0},
#         },
#         {
#             "codigo": "CORR-08",
#             "elemento_a": "p1:OBRA",
#             "elemento_b": "p1:LIBRO",
#             "evidencia": {
#                 "cant_determinantes_a": 1,
#                 "cant_determinantes_b": 1,
#                 "cant_determinados_a": 3,
#                 "cant_determinados_b": 3,
#             },
#         },
#         {
#             "codigo": "CORR-07",
#             "elemento_a": "p1:OBRA_ESCRITOR.codigo_obra->p1:OBRA.codigo_obra#0",
#             "elemento_b": "p1:LIBRO_AUTOR.id_libro->p1:LIBRO.id_libro#0",
#             "evidencia": {
#                 "criterio_previo": "relaciones_y_atributo_origen_asociados",
#                 "extremo_destino_asociado": True,
#             },
#         },
#     ]
#     seleccion = {
#         "plantillas_asociadas": [
#             {"hallazgo": h, "plantilla": catalogo[h["codigo"]]} for h in pruebas
#         ]
#     }
#     salida = generar_retroalimentacion_especifica(seleccion)
#     print("Explicaciones generadas:", len(salida["explicaciones"]))
#     print("Explicaciones pendientes:", len(salida["pendientes"]))
#     for explicacion in salida["explicaciones"]:
#         print(explicacion["codigo"], "-", explicacion["texto"])
#     for pendiente in salida["pendientes"]:
#         print("PENDIENTE:", pendiente)
