from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.responses import ApiResponse, ok
from app.dependencies.auth import get_usuario_actual
from app.dependencies.database import get_db
from app.schemas.foto import FotoEstadoUpdate
from app.services import foto_service

router = APIRouter(prefix="/api/fotos", tags=["Fotos"], dependencies=[Depends(get_usuario_actual)])


@router.patch(
    "/{foto_id}/estado",
    response_model=ApiResponse,
    summary="Quitar una foto",
    description="Deja de mostrarse en el trabajo (ANULADO). El archivo se conserva.",
)
def quitar(foto_id: int, body: FotoEstadoUpdate, db: Session = Depends(get_db)):
    return ok(foto_service.quitar(db, foto_id), "Foto quitada correctamente")
