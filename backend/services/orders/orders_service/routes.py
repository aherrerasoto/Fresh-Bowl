from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session

from fb_common.service_auth import require_roles

from orders_service import service
from orders_service.database import get_db
from orders_service.integrations import (
    get_identity_client,
    get_inventory_client,
)
from orders_service.schemas import (
    OrderCreate,
    OrderResponse,
    OrderStatusUpdate,
)

router = APIRouter(prefix="/orders", tags=["Orders"])

STAFF = ("administrador", "tecnico")

ERRORS = {
    "client_not_found": (404, "Cliente no encontrado"),
    "address_required": (422, "Debe ingresar una dirección para el despacho"),
    "duplicate_items": (422, "No repita ingredientes en el pedido"),
    "ingredient_not_found": (404, "Uno de los ingredientes no existe"),
    "ingredient_unavailable": (409, "Uno de los ingredientes no está disponible"),
    "insufficient_stock": (
        409,
        "No hay stock suficiente de uno de los ingredientes",
    ),
}


@router.get(
    "/",
    response_model=list[OrderResponse],
    dependencies=[Depends(require_roles(*STAFF))],
)
def list_orders(db: Session = Depends(get_db)):
    return service.get_orders(db)


@router.get(
    "/{order_id}",
    response_model=OrderResponse,
    dependencies=[Depends(require_roles(*STAFF))],
)
def get_order(order_id: int, db: Session = Depends(get_db)):
    order = service.get_order(db, order_id)

    if not order:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")

    return order


@router.post("/", response_model=OrderResponse, status_code=201)
def create_order(
    data: OrderCreate,
    db: Session = Depends(get_db),
    inventory=Depends(get_inventory_client),
    identity=Depends(get_identity_client),
):
    order = service.create_order(db, data, inventory, identity)

    if isinstance(order, str) and order in ERRORS:
        status_code, message = ERRORS[order]
        raise HTTPException(status_code=status_code, detail=message)

    return order


@router.patch(
    "/{order_id}/status",
    response_model=OrderResponse,
    dependencies=[Depends(require_roles(*STAFF))],
)
def change_order_status(
    order_id: int,
    data: OrderStatusUpdate,
    db: Session = Depends(get_db),
):
    order = service.update_order_status(db, order_id, data)

    if not order:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")

    return order
