"""M-05: Sincronización del catálogo de plantillas de Excel a JSON."""
import hashlib
import json
import re
from pathlib import Path
from openpyxl import load_workbook

CARPETA = Path(__file__).resolve().parent
EXCEL = CARPETA / "catalogo_plantillas.xlsx"
JSON = CARPETA / "catalogo_plantillas.json"
HOJAS = ("Diagnósticos", "Correspondencias", "Divergencias", "Resultados generales")
COLUMNAS = (
    "Código de plantilla",
    "Clasificación asociada",
    "Nombre",
    "Condición de selección",
    "Variables",
    "Plantilla explicativa",
    "Ejemplo generado",
    "Alcance / precaución",
)


def sincronizar_catalogo() -> dict:
    """Regenera el JSON solo si cambió el Excel y pasó las validaciones."""
    if not EXCEL.is_file():
        raise FileNotFoundError(f"No se encontró el archivo Excel: {EXCEL}")

    huella = hashlib.sha256(EXCEL.read_bytes()).hexdigest()
    if JSON.exists():
        try:
            actual = json.loads(JSON.read_text(encoding="utf-8"))
            if actual.get("sha256_excel") == huella:
                return actual
        except (ValueError, TypeError, AttributeError):
            pass

    libro = load_workbook(EXCEL, read_only=True, data_only=True)
    plantillas = []
    identificadores = set()
    try:
        for nombre_hoja in HOJAS:
            if nombre_hoja not in libro.sheetnames:
                raise ValueError(f"Falta la hoja requerida: {nombre_hoja}")
            filas = libro[nombre_hoja].iter_rows(values_only=True)
            cabeceras = next(filas, None)
            if not cabeceras or tuple(cabeceras[: len(COLUMNAS)]) != COLUMNAS:
                raise ValueError(f"Encabezados inesperados en: {nombre_hoja}")

            for num_fila, fila in enumerate(filas, start=2):
                if not any(valor is not None for valor in fila):
                    continue
                valores = dict(zip(COLUMNAS, fila))
                ident = str(valores["Código de plantilla"] or "").strip()
                codigo = str(valores["Clasificación asociada"] or "").strip()
                if not ident or not codigo or ident != f"PL-{codigo}":
                    raise ValueError(
                        f"Código inválido en {nombre_hoja}, fila {num_fila}"
                    )
                if ident in identificadores:
                    raise ValueError(f"Plantilla duplicada: {ident}")
                identificadores.add(ident)
                condicion = str(valores["Condición de selección"] or "").strip()
                texto = str(valores["Plantilla explicativa"] or "").strip()
                variables = [
                    v.strip()
                    for v in str(valores["Variables"] or "").split(",")
                    if v.strip()
                ]
                marcadores = set(re.findall(r"\{([^{}]+)\}", texto))
                if not condicion or not texto or marcadores != set(variables):
                    raise ValueError(f"Condición o variables inconsistentes en {ident}")
                plantillas.append(
                    {
                        "identificador": ident,
                        "clasificacion": codigo,
                        "grupo": nombre_hoja,
                        "nombre": str(valores["Nombre"] or "").strip(),
                        "condicion": condicion,
                        "variables": variables,
                        "texto": texto,
                        "ejemplo": str(valores["Ejemplo generado"] or "").strip(),
                        "precaucion": str(
                            valores["Alcance / precaución"] or ""
                        ).strip(),
                    }
                )
    finally:
        libro.close()

    contenido = {"sha256_excel": huella, "plantillas": plantillas}
    temporal = JSON.with_suffix(".json.tmp")
    temporal.write_text(
        json.dumps(contenido, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    temporal.replace(JSON)
    return contenido

# Main para pruebas rápidas
if __name__ == "__main__":
    catalogo = sincronizar_catalogo()
    print("[M-05] Plantillas sincronizadas:", len(catalogo["plantillas"]))
    for grupo in HOJAS:
        print(f"  {grupo}:", sum(p["grupo"] == grupo for p in catalogo["plantillas"]))
    print("Archivo JSON:", JSON)
