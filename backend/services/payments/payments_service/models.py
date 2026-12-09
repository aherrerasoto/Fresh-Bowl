from sqlalchemy import Column, DateTime, Integer, String
from sqlalchemy.sql import func

from payments_service.database import Base


class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)

    # Referencia lógica a Orders. NO es clave foránea: la tabla de pedidos
    # pertenece a otro servicio. Un pedido solo puede tener un pago.
    order_id = Column(Integer, nullable=False, unique=True)

    amount = Column(Integer, nullable=False)
    payment_method = Column(String(30), nullable=False)
    status = Column(String(20), nullable=False, default="pendiente")

    provider_reference = Column(String(100), nullable=True)
    # Id de correlación de la solicitud que originó el pago
    request_id = Column(String(64), nullable=True)

    created_at = Column(DateTime(timezone=True), server_default=func.now())
