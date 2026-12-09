"""Rutas internas de Orders: las usan Payments y GraphQL."""
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from fb_common.service_auth import require_callers

from orders_service import service
from orders_service.database import get_db
from orders_service.schemas import OrderResponse, OrderStatusUpdate, OrderSummary

router = APIRouter(prefix="/internal/v1/orders", tags=["Internal"])


@router.get(
    "/",
    response_model=list[OrderResponse],
    dependencies=[Depends(require_callers("graphql"))],
)
def internal_list_orders(db: Session = Depends(get_db)):
    return service.get_orders(db)


# Debe declararse antes de "/{order_id}" para que "summary" no se interprete como id
@router.get(
    "/summary",
    response_model=OrderSummary,
    dependencies=[Depends(require_callers("graphql"))],
)
def internal_summary(db: Session = Depends(get_db)):
    return service.get_summary(db)


@router.get(
    "/{order_id}",
    response_model=OrderResponse,
    dependencies=[Depends(require_callers("payments", "graphql"))],
)
def internal_get_order(order_id: int, db: Session = Depends(get_db)):
    order = service.get_order(db, order_id)

    if not order:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")

    return order


@router.patch(
    "/{order_id}/status",
    response_model=OrderResponse,
    dependencies=[Depends(require_callers("payments"))],
)
def internal_update_status(
    order_id: int,
    data: OrderStatusUpdate,
    db: Session = Depends(get_db),
):
    order = service.update_order_status(db, order_id, data)

    if not order:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")

    return order
