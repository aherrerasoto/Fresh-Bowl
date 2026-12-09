from helpers import as_role

ADMIN = as_role("administrador")


def order_data(**overrides):
    data = {
        "customer_name": "Ana Pérez",
        "customer_email": "ana@example.com",
        "customer_phone": "+56912345678",
        "delivery_method": "retiro",
        "items": [
            {"ingredient_id": 1, "quantity": 2},
            {"ingredient_id": 2, "quantity": 1},
        ],
    }
    data.update(overrides)
    return data


def create_test_order(client, **overrides):
    return client.post("/api/v1/orders/", json=order_data(**overrides)).json()


def test_create_order(client):
    response = client.post("/api/v1/orders/", json=order_data())

    assert response.status_code == 201
    assert response.json()["status"] == "pendiente"
    assert response.json()["total"] == 4800
    assert len(response.json()["items"]) == 2


def test_order_prices_come_from_inventory_not_from_client(client, fake_inventory):
    data = order_data()
    data["items"][0]["unit_price"] = 1  # el cliente intenta manipular el precio

    response = client.post("/api/v1/orders/", json=data)

    assert response.status_code == 201
    assert response.json()["items"][0]["unit_price"] == 1800
    assert response.json()["total"] == 4800


def test_order_consults_inventory_over_http(client, fake_inventory):
    client.post("/api/v1/orders/", json=order_data())

    assert fake_inventory.calls == [
        [
            {"ingredient_id": 1, "quantity": 2},
            {"ingredient_id": 2, "quantity": 1},
        ]
    ]


def test_order_with_size_adds_base_price(client):
    response = client.post("/api/v1/orders/", json=order_data(size="grande"))

    assert response.status_code == 201
    assert response.json()["size"] == "grande"
    assert response.json()["base_price"] == 7500
    assert response.json()["total"] == 7500 + 4800


def test_order_with_normal_size(client):
    response = client.post("/api/v1/orders/", json=order_data(size="normal"))

    assert response.json()["base_price"] == 5500
    assert response.json()["total"] == 5500 + 4800


def test_order_rejects_invalid_size(client):
    response = client.post("/api/v1/orders/", json=order_data(size="gigante"))

    assert response.status_code == 422


def test_list_orders(client):
    create_test_order(client)

    response = client.get("/api/v1/orders/", headers=ADMIN)

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_technician_can_list_orders(client):
    create_test_order(client)

    response = client.get("/api/v1/orders/", headers=as_role("tecnico"))

    assert response.status_code == 200


def test_get_order(client):
    order = create_test_order(client)

    response = client.get(f"/api/v1/orders/{order['id']}", headers=ADMIN)

    assert response.status_code == 200
    assert response.json()["id"] == order["id"]


def test_get_unknown_order(client):
    response = client.get("/api/v1/orders/999", headers=ADMIN)

    assert response.status_code == 404


def test_update_order_status(client):
    order = create_test_order(client)

    response = client.patch(
        f"/api/v1/orders/{order['id']}/status",
        json={"status": "confirmado"},
        headers=ADMIN,
    )

    assert response.status_code == 200
    assert response.json()["status"] == "confirmado"


def test_invalid_status_is_rejected(client):
    order = create_test_order(client)

    response = client.patch(
        f"/api/v1/orders/{order['id']}/status",
        json={"status": "inventado"},
        headers=ADMIN,
    )

    assert response.status_code == 422


def test_order_with_insufficient_stock(client):
    data = order_data()
    data["items"][0]["quantity"] = 50

    response = client.post("/api/v1/orders/", json=data)

    assert response.status_code == 409


def test_order_rejects_unavailable_ingredient(client, fake_inventory):
    fake_inventory.catalog[1]["available"] = False

    response = client.post("/api/v1/orders/", json=order_data())

    assert response.status_code == 409


def test_order_requires_delivery_address(client):
    response = client.post(
        "/api/v1/orders/", json=order_data(delivery_method="despacho")
    )

    assert response.status_code == 422


def test_order_with_delivery_address(client):
    response = client.post(
        "/api/v1/orders/",
        json=order_data(delivery_method="despacho", delivery_address="Calle 123"),
    )

    assert response.status_code == 201


def test_order_rejects_invalid_ingredient(client):
    data = order_data()
    data["items"][0]["ingredient_id"] = 999

    response = client.post("/api/v1/orders/", json=data)

    assert response.status_code == 404


def test_order_rejects_duplicate_ingredients(client, fake_inventory):
    data = order_data()
    data["items"][1]["ingredient_id"] = 1

    response = client.post("/api/v1/orders/", json=data)

    assert response.status_code == 422
    assert fake_inventory.calls == []  # ni siquiera se consulta a Inventory


def test_order_with_registered_client(client):
    response = client.post("/api/v1/orders/", json=order_data(client_id=1))

    assert response.status_code == 201
    assert response.json()["client_id"] == 1


def test_order_with_unknown_client(client):
    response = client.post("/api/v1/orders/", json=order_data(client_id=77))

    assert response.status_code == 404


def test_guest_can_create_order(client):
    response = client.post("/api/v1/orders/", json=order_data())

    assert response.status_code == 201


def test_orders_cannot_be_listed_without_login(client):
    response = client.get("/api/v1/orders/")

    assert response.status_code == 401


def test_client_role_cannot_list_orders(client):
    response = client.get("/api/v1/orders/", headers=as_role("cliente"))

    assert response.status_code == 403
