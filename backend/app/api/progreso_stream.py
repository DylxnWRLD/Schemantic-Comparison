"""Formato NDJSON para transmitir estados reales del procesamiento."""
import json
import logging
from fastapi.responses import StreamingResponse

logger = logging.getLogger(__name__)


def flujo_progreso(generador, mensaje_error: str):
    async def transmitir():
        try:
            async for evento in generador:
                yield json.dumps(evento, ensure_ascii=False) + "\n"
        except Exception:
            logger.exception(mensaje_error)
            yield json.dumps({"tipo": "error", "mensaje": mensaje_error}, ensure_ascii=False) + "\n"
    return StreamingResponse(
        transmitir(), media_type="application/x-ndjson",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
