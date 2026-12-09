from helpers import (
    DownOrders,
    OrdersDownOnConfirm,
    as_role,
)
from payments_service.integrations import get_orders_client
from payments_service.main import app

ADMIN = as_role("administrador")


def pay(client, order_id=1, method="tarjeta"):
    return client.post(
        "/api/v1/payments/",
        json={"order_id": order_id, "payment_method": method},
    )


def test_create_payment(client):
    response = pay(client)

    assert response.status_code == 201
    assert response.json()["status"] == "aprobado"
    assert response.json()["amount"] == 3600
    assert response.json()["provider_reference"] is not None


def test_payment_amount_comes_from_order_not_from_client(client):
    response = client.post(
        "/api/v1/payments/",
        json={"order_id": 1, "payment_method": "tarjeta", "amount": 1},
    )

    assert response.json()["amount"] == 3600


def test_payment_confirms_order_through_orders_service(client, fake_orders):
    pay(client)

    assert fake_orders.confirmed == [1]
    assert fake_orders.orders[1]["status"] == "confirmado"


def test_duplicate_payment_is_rejected(client):
    assert pay(client).status_code == 201
    assert pay(client).status_code == 409


def test_payment_for_nonexistent_order(client):
    response = pay(client, order_id=999)

    assert response.status_code == 404


def test_payment_for_cancelled_order(client, fake_orders):
    fake_orders.orders[1]["status"] = "cancelado"

    response = pay(client)

    assert response.status_code == 409
    assert fake_orders.confirmed == []


def test_invalid_payment_method(client):
    response = pay(client, method="bitcoin")

    assert response.status_code == 422


def test_zero_amount_order_is_rejected_by_provider(client, fake_orders):
    fake_orders.orders[1]["total"] = 0

    response = pay(client)

    assert response.status_code == 201
    assert response.json()["status"] == "rechazado"
    assert fake_orders.confirmed == []


def test_list_payments(client):
    pay(client, method="transferencia")

    response = client.get("/api/v1/payments/", headers=ADMIN)

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_get_payment(client):
    payment_id = pay(client).json()["id"]

    response = client.get(f"/api/v1/payments/{payment_id}", headers=ADMIN)

    assert response.status_code == 200


def test_get_unknown_payment(client):
    response = client.get("/api/v1/payments/999", headers=ADMIN)

    assert response.status_code == 404


# ------------------------------------------------------------- seguridad
def test_list_payments_without_login(client):
    response = client.get("/api/v1/payments/")

    assert response.status_code == 401


def test_client_role_cannot_list_payments(client):
    response = client.get("/api/v1/payments/", headers=as_role("cliente"))

    assert response.status_code == 403


def test_technician_can_list_payments(client):
    response = client.get("/api/v1/payments/", headers=as_role("tecnico"))

    assert response.status_code == 200


# ------------------------------------------------- dependencia con Orders
def test_orders_service_down_returns_503(client):
    app.dependency_overrides[get_orders_client] = lambda: DownOrders()

    response = pay(client)

    assert response.status_code == 503


def test_payment_not_saved_if_order_cannot_be_confirmed(client):
    app.dependency_overrides[get_orders_client] = lambda: OrdersDownOnConfirm()

    first = pay(client)
    listing = client.get("/api/v1/payments/", headers=ADMIN)

    assert first.status_code == 503
    assert listing.json() == []


def test_payment_stores_request_id_for_traceability(client):
    response = client.post(
        "/api/v1/payments/",
        json={"order_id": 1, "payment_method": "tarjeta"},
        headers={"X-Request-Id": "ui-corr-0200-abcdef"},
    )

    assert response.status_code == 201
    assert response.json()["request_id"] == "ui-corr-0200-abcdef"
    assert response.headers["X-Request-Id"] == "ui-corr-0200-abcdef"
