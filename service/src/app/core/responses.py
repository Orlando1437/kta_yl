from typing import Any

from fastapi.responses import JSONResponse
from pydantic import BaseModel


class ApiResponse(BaseModel):
    success: bool
    message: str
    data: Any = None


def ok(data: Any = None, message: str = "Operación realizada correctamente") -> ApiResponse:
    return ApiResponse(success=True, message=message, data=data)


def error(message: str, http_status: int = 400, data: Any = None) -> JSONResponse:
    return JSONResponse(
        status_code=http_status,
        content={"success": False, "message": message, "data": data},
    )
