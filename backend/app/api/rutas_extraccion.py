"""Endpoint HTTP para extraer los elementos de dos esquemas."""

import logging
import tempfile

from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.m06_coordinacion.coordinador import coordinar_extraccion

router = APIRouter(prefix="/api", tags=["Extracción"])

logger = logging.getLogger(__name__)

# Límite de tamaño por PDF: 20 MB.
MAX_BYTES = 20 * 1024 * 1024


def guardar_pdf(archivo: UploadFile, destino: Path) -> None:
    """Valida y guarda temporalmente un documento PDF."""

    nombre = archivo.filename or ""

    if not nombre.lower().endswith(".pdf"):
        raise HTTPException(
            status_code=400,
            detail="Solo se permiten archivos PDF.",
        )

    archivo.file.seek(0)

    # Comprobar la firma básica del formato PDF.
    cabecera = archivo.file.read(5)

    if cabecera != b"%PDF-":
        raise HTTPException(
            status_code=400,
            detail=f"El archivo {nombre} no parece ser un PDF válido.",
        )

    archivo.file.seek(0)

    total = 0

    with destino.open("wb") as salida:
        while True:
            bloque = archivo.file.read(1024 * 1024)

            if not bloque:
                break

            total += len(bloque)

            if total > MAX_BYTES:
                raise HTTPException(
                    status_code=413,
                    detail=f"El archivo {nombre} supera el límite de 20 MB.",
                )

            salida.write(bloque)


@router.post("/extraer")
def extraer_esquemas(
    archivoA: UploadFile = File(...),
    archivoB: UploadFile = File(...),
):
    """Recibe dos PDF y solicita su interpretación a M-06."""

    nombre_a = Path(archivoA.filename or "esquemaA.pdf").name
    nombre_b = Path(archivoB.filename or "esquemaB.pdf").name

    try:
        # Carpeta temporal que se elimina automáticamente al salir.
        with tempfile.TemporaryDirectory() as directorio:
            carpeta = Path(directorio)

            ruta_a = carpeta / "esquema_A.pdf"
            ruta_b = carpeta / "esquema_B.pdf"

            guardar_pdf(archivoA, ruta_a)
            guardar_pdf(archivoB, ruta_b)

            resultado = coordinar_extraccion(
                ruta_a=ruta_a,
                ruta_b=ruta_b,
                nombre_a=nombre_a,
                nombre_b=nombre_b,
            )

            return resultado

    except HTTPException:
        raise

    except Exception as error:
        logger.exception("Error durante la extracción de esquemas")

        raise HTTPException(
            status_code=500,
            detail="Ocurrió un error durante la extracción de los esquemas.",
        ) from error

    finally:
        archivoA.file.close()
        archivoB.file.close()


@router.post("/extraer/progreso")
async def extraer_con_progreso(
    archivoA: UploadFile = File(...),
    archivoB: UploadFile = File(...),
):
    """Envía estados reales de interpretación y construcción de cada esquema."""
    from app.m06_coordinacion.coordinador import coordinar_extraccion_progreso
    from app.api.progreso_stream import flujo_progreso

    async def pasos():
        try:
            with tempfile.TemporaryDirectory() as directorio:
                carpeta = Path(directorio)
                ruta_a, ruta_b = carpeta / "esquema_A.pdf", carpeta / "esquema_B.pdf"
                yield {"tipo": "inicio", "paso": "validar_archivos"}
                guardar_pdf(archivoA, ruta_a)
                guardar_pdf(archivoB, ruta_b)
                yield {"tipo": "completado", "paso": "validar_archivos"}
                async for evento in coordinar_extraccion_progreso(
                    ruta_a,
                    ruta_b,
                    Path(archivoA.filename or "esquemaA.pdf").name,
                    Path(archivoB.filename or "esquemaB.pdf").name,
                ):
                    yield evento
        finally:
            archivoA.file.close()
            archivoB.file.close()

    return flujo_progreso(pasos(), "Ocurrió un error durante la extracción.")
