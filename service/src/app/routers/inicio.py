from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.responses import ApiResponse, ok
from app.dependencies.auth import get_usuario_actual
from app.dependencies.database import get_db
from app.services import inicio_service

router = APIRouter(prefix="/api/inicio", tags=["Inicio"], dependencies=[Depends(get_usuario_actual)])


@router.get(
    "",
    response_model=ApiResponse,
    summary="Resumen de la pantalla de inicio",
    description=(
        "Trabajos activos (con avance), piezas y trabajadores de hoy, y cuanto se debe a los "
        "trabajadores (jornadas pendientes al precio actual) y desde que fecha."
    ),
)
def resumen(db: Session = Depends(get_db)):
    return ok(inicio_service.resumen(db))
