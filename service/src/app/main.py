from pathlib import Path

from fastapi import Depends, FastAPI
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session
from starlette.exceptions import HTTPException as StarletteHTTPException

from app.core.almacenamiento import AlmacenLocal
from app.core.config import APP_NAME, CORS_ORIGINS, FOTOS_ALMACEN, FOTOS_DIR_LOCAL
from app.dependencies.database import get_db
from app.exceptions.base import AppException
from app.exceptions.handlers import (
    app_exception_handler,
    generic_exception_handler,
    http_exception_handler,
    integrity_error_handler,
    validation_exception_handler,
)
from app.routers import (
    asignaciones,
    auth,
    clientes,
    fotos,
    inicio,
    jornadas,
    log_cambios,
    pagos,
    trabajadores,
    trabajos,
    unidades,
    usuarios,
)

app = FastAPI(
    title=APP_NAME,
    description="API de kta_yl: clientes, trabajos, trabajadores, jornadas y pagos.",
    version="1.0.0",
    redirect_slashes=False,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.add_exception_handler(AppException, app_exception_handler)
app.add_exception_handler(StarletteHTTPException, http_exception_handler)
app.add_exception_handler(RequestValidationError, validation_exception_handler)
app.add_exception_handler(IntegrityError, integrity_error_handler)
app.add_exception_handler(Exception, generic_exception_handler)

app.include_router(auth.router)
app.include_router(inicio.router)
app.include_router(usuarios.router)
app.include_router(unidades.router)
app.include_router(clientes.router)
app.include_router(trabajadores.router)
app.include_router(trabajos.router)
app.include_router(asignaciones.router)
app.include_router(jornadas.router)
app.include_router(pagos.router)
app.include_router(fotos.router)
app.include_router(log_cambios.router)

# Fotos guardadas en carpeta (solo en desarrollo; en produccion las sirve R2).
if FOTOS_ALMACEN == "local":
    Path(FOTOS_DIR_LOCAL).mkdir(parents=True, exist_ok=True)
    app.mount(AlmacenLocal.PREFIJO_URL, StaticFiles(directory=FOTOS_DIR_LOCAL), name="uploads")


@app.get("/", tags=["Estado"], summary="Servicio activo")
def raiz():
    return {"message": f"{APP_NAME} funcionando"}


@app.get("/health", tags=["Estado"], summary="Estado del servicio y la base de datos")
def health(db: Session = Depends(get_db)):
    db.execute(text("SELECT 1"))
    return {"status": "ok", "database": "ok"}
