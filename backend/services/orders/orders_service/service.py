import hashlib
import json

from sqlalchemy import func
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from fb_common.observability import current_request_id

from orders_service.config import settings
from orders_service.models import Order, OrderItem
from orders_service.schemas import OrderCreate, OrderStatusUpdate


def get_orders(db: Session):
    return db.query(Order).order_by(Order.id.desc()).all()


def get_orders_by_owner(db: Session, user_id: int):
    return (
        db.query(Order)
        .filter(Order.owner_user_id == user_id)
        .order_by(Order.id.desc())
        .all()
    )


def get_order(db: Session, order_id: int):
    return db.query(Order).filter(Order.id == order_id).first()


def get_summary(db: Session) -> dict:
    total_orders = db.query(Order).count()

    total_sales = (
        db.query(func.sum(Order.total))
        .filter(Order.status != "cancelado")
        .scalar()
    )

    return {"total_orders": total_orders, "total_sales": total_sales or 0}


def request_hash(data: OrderCreate) -> str:
    payload = json.dumps(data.model_dump(), sort_keys=True, default=str)
    return hashlib.sha256(payload.encode()).hexdigest()


def find_by_idempotency(db: Session, owner_user_id, key: str):
    query = db.query(Order).filter(Order.idempotency_key == key)

    if owner_user_id is None:
        query = query.filter(Order.owner_user_id.is_(None))
    else:
        query = query.filter(Order.owner_user_id == owner_user_id)

    return query.first()


def create_order(
    db: Session,
    data: OrderCreate,
    inventory,
    clients,
    owner_user_id=None,
    idempotency_key=None,
):
    """Crea un pedido.

    Orders solo es dueño de sus pedidos. Para validar al cliente y calcular
    precios consulta a Clients e Inventory por HTTP (nunca por base de datos).

    Idempotencia: si llega una clave ya usada por el mismo propietario con el
    mismo contenido se devuelve el pedido original (tupla (pedido, True)) sin
    descontar nada otra vez; con contenido distinto se devuelve
    "idempotency_conflict". El retorno es siempre (resultado, repetido).
    """
    digest = request_hash(data)

    if idempotency_key:
        previous = find_by_idempotency(db, owner_user_id, idempotency_key)

        if previous is not None:
            if previous.request_hash != digest:
                return "idempotency_conflict", False
            return previous, True

    try:
        result = _build_order(db, data, inventory, clients, owner_user_id, idempotency_key, digest)
    except IntegrityError:
        # Dos reintentos simultáneos con la misma clave: gana el primero
        db.rollback()
        previous = find_by_idempotency(db, owner_user_id, idempotency_key)

        if previous is None:
            raise
        return previous, True

    return result, False


def _build_order(db, data, inventory, clients, owner_user_id, idempotency_key, digest):
    if data.client_id is not None:
        if not clients.client_exists(data.client_id):
            return "client_not_found"

    if data.delivery_method == "despacho" and not data.delivery_address:
        return "address_required"

    ingredient_ids = [item.ingredient_id for item in data.items]

    if len(ingredient_ids) != len(set(ingredient_ids)):
        return "duplicate_items"

    quote = inventory.quote(
        [
            {"ingredient_id": item.ingredient_id, "quantity": item.quantity}
            for item in data.items
        ]
    )

    # Un str es un código de error de negocio devuelto por Inventory
    if isinstance(quote, str):
        return quote

    base_price = settings.SIZE_PRICES.get(data.size, 0) if data.size else 0

    order_items = [
        OrderItem(
            ingredient_id=line["ingredient_id"],
            ingredient_name=line["ingredient_name"],
            quantity=line["quantity"],
            unit_price=line["unit_price"],
            subtotal=line["subtotal"],
        )
        for line in quote["items"]
    ]

    order = Order(
        client_id=data.client_id,
        owner_user_id=owner_user_id,
        idempotency_key=idempotency_key,
        request_hash=digest,
        request_id=current_request_id(),
        customer_name=data.customer_name,
        customer_email=data.customer_email,
        customer_phone=data.customer_phone,
        delivery_method=data.delivery_method,
        delivery_address=data.delivery_address,
        size=data.size,
        base_price=base_price,
        status="pendiente",
        total=base_price + quote["total"],
        items=order_items,
    )

    db.add(order)
    db.commit()
    db.refresh(order)

    return order


def update_order_status(db: Session, order_id: int, data: OrderStatusUpdate):
    order = get_order(db, order_id)

    if not order:
        return None

    order.status = data.status

    db.commit()
    db.refresh(order)

    return order
