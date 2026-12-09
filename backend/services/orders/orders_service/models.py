from sqlalchemy import Column, DateTime, ForeignKey, Integer, String, Text, UniqueConstraint
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func

from orders_service.database import Base


class Order(Base):
    __tablename__ = "orders"
    __table_args__ = (
        UniqueConstraint("owner_user_id", "idempotency_key", name="uq_order_owner_idem"),
    )

    id = Column(Integer, primary_key=True, index=True)

    # Referencia lógica a Identity. NO es clave foránea: esa tabla pertenece
    # a otro servicio y otra base de datos.
    client_id = Column(Integer, nullable=True, index=True)

    # Propietario del pedido: id de usuario (servicio Auth) tomado de la
    # identidad que valida el Gateway, NUNCA del cuerpo de la solicitud.
    # NULL = pedido de invitado.
    owner_user_id = Column(Integer, nullable=True, index=True)

    # Idempotencia: misma clave + mismo contenido = mismo pedido (reintentos).
    idempotency_key = Column(String(80), nullable=True)
    # Id de correlación de la solicitud que creó el pedido (evidencia UI -> dato)
    request_id = Column(String(64), nullable=True)
    request_hash = Column(String(64), nullable=True)

    customer_name = Column(String(120), nullable=False)
    customer_email = Column(String(150), nullable=False)
    customer_phone = Column(String(20), nullable=False)

    delivery_method = Column(String(20), nullable=False)
    delivery_address = Column(Text, nullable=True)

    size = Column(String(20), nullable=True)
    base_price = Column(Integer, nullable=False, default=0)

    status = Column(String(30), nullable=False, default="pendiente")
    total = Column(Integer, nullable=False, default=0)

    created_at = Column(DateTime(timezone=True), server_default=func.now())

    items = relationship(
        "OrderItem",
        back_populates="order",
        cascade="all, delete-orphan",
    )


class OrderItem(Base):
    __tablename__ = "order_items"

    id = Column(Integer, primary_key=True, index=True)

    order_id = Column(Integer, ForeignKey("orders.id"), nullable=False)

    # Referencia lógica a Inventory (sin clave foránea). Se guardan nombre y
    # precio unitario como "foto" del momento de la compra.
    ingredient_id = Column(Integer, nullable=False)
    ingredient_name = Column(String(100), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Integer, nullable=False)
    subtotal = Column(Integer, nullable=False)

    order = relationship("Order", back_populates="items")
