"""Aplicación FastAPI local (single-user, sin autenticación).

Privacidad (Principio III): la app se enlaza a 127.0.0.1 (ver run en quickstart);
ningún dato de perfil sale de la máquina. La única conexión externa permitida es
la descarga de precios en solo lectura (capa de mercado).
"""

from __future__ import annotations

from fastapi import FastAPI

from src.api.routes import router
from src.common.disclaimer import DISCLAIMER

app = FastAPI(
    title="RoboAdvisor Educativo de Carteras de ETFs",
    version="1.0.0",
    description=(
        "API REST local para un roboadvisor educativo. " + DISCLAIMER
    ),
)

app.include_router(router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok", "disclaimer": DISCLAIMER}
