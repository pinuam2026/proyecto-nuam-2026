# punto de entrada principal de la api de nuam en fastapi
# incluye cors para conectar con nextjs y cabeceras de seguridad

from dotenv import load_dotenv
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

load_dotenv()

from app.api.router import api_router
from app.api.routes import health
from app.core.logger import log

app = FastAPI(
    title="Mantenedor de Calificaciones Tributarias",
    description="api para la gestion de calificaciones tributarias de nuam",
    version="1.0.0",
)

# paso 1: permitir peticiones desde el frontend en localhost:3000
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def agregar_cabeceras_seguridad(request: Request, call_next):
    # paso 2: agregar cabeceras de seguridad http en todas las respuestas
    response = await call_next(request)
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
    response.headers["Content-Security-Policy"] = "default-src 'self'; frame-ancestors 'none'"
    return response


# paso 3: registrar rutas de salud y endpoints v1
app.include_router(health.router)
app.include_router(api_router, prefix="/api/v1")

log.info("API_INICIADA | servidor fastapi nuam listo")
