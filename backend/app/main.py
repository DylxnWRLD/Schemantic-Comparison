"""Aplicación FastAPI del prototipo Schemantic Comparison."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.rutas_extraccion import router as rutas_extraccion
from app.api.rutas_comparacion import router as rutas_comparacion

app = FastAPI(
    title="Schemantic Comparison API",
    description="API del método computacional de comparación semántica.",
    version="0.1.0",
)

# Permitir peticiones desde React durante el desarrollo local.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ],
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["*"],
)

# Registrar los endpoints de extracción.
app.include_router(rutas_extraccion)
app.include_router(rutas_comparacion)


@app.get("/")
def inicio():
    return {
        "aplicacion": "Schemantic Comparison API",
        "estado": "disponible",
    }
