from typing import Optional

from fastapi import APIRouter, Depends, Header, HTTPException, Response
from sqlalchemy.orm import Session

from fb_common.service_auth import (
    Principal,
    get_principal,
    require_authenticated,
    require_roles,
)

from orders_service import service
from orders_service.database import get_db
from orders_service.integrations import (
    get_clients_client,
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
    "idempotency_conflict": (
        409,
        "La clave de idempotencia ya se usó con un pedido distinto",
    ),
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


# Debe declararse antes de "/{order_id}" para que "mine" no se interprete como id
@router.get("/mine", response_model=list[OrderResponse])
def list_my_orders(
    principal: Principal = Depends(require_authenticated()),
    db: Session = Depends(get_db),
):
    """Pedidos del usuario autenticado (el filtro sale de la identidad, no de la URL)."""
    return service.get_orders_by_owner(db, principal.user_id)


@router.get("/{order_id}", response_model=OrderResponse)
def get_order(
    order_id: int,
    principal: Principal = Depends(require_authenticated()),
    db: Session = Depends(get_db),
):
    order = service.get_order(db, order_id)

    if not order:
        raise HTTPException(status_code=404, detail="Pedido no encontrado")

    # Propiedad: el personal ve cualquier pedido; un cliente solo los suyos
    if principal.role not in STAFF and order.owner_user_id != principal.user_id:
        raise HTTPException(
            status_code=403,
            detail="No tiene permiso para ver un pedido que no es suyo",
        )

    return order


@router.post("/", response_model=OrderResponse, status_code=201)
def create_order(
    data: OrderCreate,
    response: Response,
    db: Session = Depends(get_db),
    inventory=Depends(get_inventory_client),
    clients=Depends(get_clients_client),
    principal: Principal = Depends(get_principal),
    idempotency_key: Optional[str] = Header(default=None, alias="Idempotency-Key"),
):
    if idempotency_key is not None and not (8 <= len(idempotency_key.strip()) <= 80):
        raise HTTPException(
            status_code=422,
            detail="Idempotency-Key debe tener entre 8 y 80 caracteres",
        )

    key = idempotency_key.strip() if idempotency_key else None

    order, replayed = service.create_order(
        db,
        data,
        inventory,
        clients,
        owner_user_id=principal.user_id,
        idempotency_key=key,
    )

    if replayed:
        response.status_code = 200
        response.headers["Idempotent-Replay"] = "true"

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
