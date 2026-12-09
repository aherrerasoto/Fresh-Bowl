"""Comportamiento ante servicios caídos y rutas internas."""
from fastapi.testclient import TestClient

from helpers import (
    GATEWAY,
    GRAPHQL,
    PAYMENTS,
    DownIdentity,
    DownInventory,
)
from orders_service.integrations import get_identity_client, get_inventory_client
from orders_service.main import app
from test_orders import create_test_order, order_data


def test_inventory_down_returns_503(client):
    app.dependency_overrides[get_inventory_client] = lambda: DownInventory()

    response = client.post("/api/v1/orders/", json=order_data())

    assert response.status_code == 503
    assert "inventory" in response.json()["detail"]


def test_identity_down_returns_503_when_client_is_given(client):
    app.dependency_overrides[get_identity_client] = lambda: DownIdentity()

    response = client.post("/api/v1/orders/", json=order_data(client_id=1))

    assert response.status_code == 503


def test_guest_order_does_not_need_identity(client):
    app.dependency_overrides[get_identity_client] = lambda: DownIdentity()

    response = client.post("/api/v1/orders/", json=order_data())

    assert response.status_code == 201


def test_no_order_is_saved_when_inventory_fails(client):
    app.dependency_overrides[get_inventory_client] = lambda: DownInventory()
    client.post("/api/v1/orders/", json=order_data())

    app.dependency_overrides[get_inventory_client] = lambda: None  # no se usa
    from helpers import as_role

    response = client.get("/api/v1/orders/", headers=as_role("administrador"))

    assert response.json() == []


# ------------------------------------------------------------ rutas internas
def test_payments_can_read_internal_order(client):
    order = create_test_order(client)

    response = client.get(f"/internal/v1/orders/{order['id']}", headers=PAYMENTS)

    assert response.status_code == 200
    assert response.json()["total"] == 4800


def test_payments_can_confirm_order(client):
    order = create_test_order(client)

    response = client.patch(
        f"/internal/v1/orders/{order['id']}/status",
        json={"status": "confirmado"},
        headers=PAYMENTS,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "confirmado"


def test_graphql_can_read_summary(client):
    create_test_order(client)
    cancelled = create_test_order(client)
    client.patch(
        f"/internal/v1/orders/{cancelled['id']}/status",
        json={"status": "cancelado"},
        headers=PAYMENTS,
    )

    response = client.get("/internal/v1/orders/summary", headers=GRAPHQL)

    assert response.status_code == 200
    assert response.json() == {"total_orders": 2, "total_sales": 4800}


def test_graphql_can_list_orders(client):
    create_test_order(client)

    response = client.get("/internal/v1/orders/", headers=GRAPHQL)

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_graphql_cannot_change_order_status(client):
    order = create_test_order(client)

    response = client.patch(
        f"/internal/v1/orders/{order['id']}/status",
        json={"status": "confirmado"},
        headers=GRAPHQL,
    )

    assert response.status_code == 403


def test_gateway_cannot_use_internal_routes(client):
    response = client.get("/internal/v1/orders/summary", headers=GATEWAY)

    assert response.status_code == 403


def test_request_without_service_credentials_is_rejected():
    with TestClient(app) as anonymous:
        response = anonymous.get("/api/v1/orders/")

    assert response.status_code == 401
