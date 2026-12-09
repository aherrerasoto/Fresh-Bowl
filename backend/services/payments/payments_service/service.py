from uuid import uuid4

from sqlalchemy.orm import Session

from fb_common.observability import current_request_id

from payments_service.models import Payment
from payments_service.schemas import PaymentCreate


def simulate_payment_provider(amount: int, payment_method: str):
    """Simula la respuesta de un proveedor externo de pagos.
    No realiza transacciones bancarias reales.
    """
    if amount <= 0:
        return {"approved": False, "reference": None}

    return {"approved": True, "reference": f"FB-{uuid4().hex[:12].upper()}"}


def get_payments(db: Session):
    return db.query(Payment).order_by(Payment.id.desc()).all()


def get_payment(db: Session, payment_id: int):
    return db.query(Payment).filter(Payment.id == payment_id).first()


def create_payment(db: Session, data: PaymentCreate, orders):
    # El pedido pertenece a Orders: se consulta por HTTP.
    order = orders.get_order(data.order_id)

    if not order:
        return "order_not_found"

    if order["status"] == "cancelado":
        return "order_cancelled"

    existing_payment = (
        db.query(Payment).filter(Payment.order_id == data.order_id).first()
    )

    if existing_payment:
        return "payment_exists"

    # El monto proviene del pedido almacenado en el backend, no del cliente.
    amount = order["total"]
    payment_result = simulate_payment_provider(amount, data.payment_method)

    if payment_result["approved"]:
        payment_status = "aprobado"
        # Si Orders no responde se lanza ServiceUnavailable y el pago NO se
        # registra, evitando un pago aprobado con pedido sin confirmar.
        orders.confirm_order(order["id"])
    else:
        payment_status = "rechazado"

    payment = Payment(
        order_id=order["id"],
        amount=amount,
        payment_method=data.payment_method,
        status=payment_status,
        provider_reference=payment_result["reference"],
        request_id=current_request_id(),
    )

    db.add(payment)
    db.commit()
    db.refresh(payment)

    return payment
