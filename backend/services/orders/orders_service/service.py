from sqlalchemy import func
from sqlalchemy.orm import Session

from orders_service.config import settings
from orders_service.models import Order, OrderItem
from orders_service.schemas import OrderCreate, OrderStatusUpdate


def get_orders(db: Session):
    return db.query(Order).order_by(Order.id.desc()).all()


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


def create_order(db: Session, data: OrderCreate, inventory, identity):
    """Crea un pedido.

    Orders solo es dueño de sus pedidos. Para validar al cliente y calcular
    precios consulta a Identity e Inventory por HTTP (nunca por base de datos).
    """
    if data.client_id is not None:
        if not identity.client_exists(data.client_id):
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
