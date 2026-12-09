"""Rutas internas de Inventory (solo servicios autorizados)."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from fb_common.service_auth import require_callers

from inventory_service import service
from inventory_service.database import get_db
from inventory_service.schemas import QuoteRequest, QuoteResponse

router = APIRouter(
    prefix="/internal/v1/ingredients",
    tags=["Internal"],
    dependencies=[Depends(require_callers("orders"))],
)

QUOTE_ERRORS = {
    "ingredient_not_found": (404, "Uno de los ingredientes no existe"),
    "ingredient_unavailable": (409, "Uno de los ingredientes no está disponible"),
    "insufficient_stock": (409, "No hay stock suficiente de uno de los ingredientes"),
}


@router.post("/quote", response_model=QuoteResponse)
def quote(data: QuoteRequest, db: Session = Depends(get_db)):
    result = service.quote_items(db, data.items)

    if isinstance(result, str):
        status_code, message = QUOTE_ERRORS[result]
        raise HTTPException(
            status_code=status_code,
            detail={"code": result, "message": message},
        )

    lines, total = result
    return {"items": lines, "total": total}
