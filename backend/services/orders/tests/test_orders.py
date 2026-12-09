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


# ------------------------------------------------- propiedad e idempotencia
def test_order_owner_comes_from_identity_not_from_body(client):
    response = client.post(
        "/api/v1/orders/",
        json=order_data(owner_user_id=999),
        headers=as_role("cliente", user_id=7),
    )

    assert response.status_code == 201
    assert response.json()["owner_user_id"] == 7


def test_guest_order_has_no_owner(client):
    assert create_test_order(client)["owner_user_id"] is None


def test_my_orders_returns_only_own_orders(client):
    mine = as_role("cliente", user_id=7)
    other = as_role("cliente", user_id=8)
    client.post("/api/v1/orders/", json=order_data(), headers=mine)
    client.post("/api/v1/orders/", json=order_data(), headers=other)
    create_test_order(client)  # invitado

    response = client.get("/api/v1/orders/mine", headers=mine)

    assert response.status_code == 200
    assert [o["owner_user_id"] for o in response.json()] == [7]


def test_my_orders_requires_login(client):
    assert client.get("/api/v1/orders/mine").status_code == 401


def test_client_can_read_own_order(client):
    headers = as_role("cliente", user_id=7)
    order = client.post("/api/v1/orders/", json=order_data(), headers=headers).json()

    assert client.get(f"/api/v1/orders/{order['id']}", headers=headers).status_code == 200


def test_client_cannot_read_foreign_order(client):
    order = client.post(
        "/api/v1/orders/", json=order_data(), headers=as_role("cliente", user_id=7)
    ).json()

    response = client.get(
        f"/api/v1/orders/{order['id']}", headers=as_role("cliente", user_id=8)
    )

    assert response.status_code == 403


def test_client_cannot_read_guest_order(client):
    order = create_test_order(client)

    response = client.get(
        f"/api/v1/orders/{order['id']}", headers=as_role("cliente", user_id=7)
    )

    assert response.status_code == 403


def test_staff_can_read_any_order(client):
    order = client.post(
        "/api/v1/orders/", json=order_data(), headers=as_role("cliente", user_id=7)
    ).json()

    assert client.get(f"/api/v1/orders/{order['id']}", headers=ADMIN).status_code == 200
    assert (
        client.get(
            f"/api/v1/orders/{order['id']}", headers=as_role("tecnico", user_id=3)
        ).status_code
        == 200
    )


def test_unknown_order_is_404_for_client(client):
    response = client.get("/api/v1/orders/9999", headers=as_role("cliente", user_id=7))

    assert response.status_code == 404


def test_idempotent_retry_returns_same_order_and_charges_once(client, fake_inventory):
    headers = {**as_role("cliente", user_id=7), "Idempotency-Key": "clave-reintento-001"}

    first = client.post("/api/v1/orders/", json=order_data(), headers=headers)
    second = client.post("/api/v1/orders/", json=order_data(), headers=headers)

    assert first.status_code == 201
    assert second.status_code == 200
    assert second.headers["Idempotent-Replay"] == "true"
    assert second.json()["id"] == first.json()["id"]
    assert len(fake_inventory.calls) == 1  # no se volvió a cotizar ni a descontar
    assert len(client.get("/api/v1/orders/mine", headers=as_role("cliente", user_id=7)).json()) == 1


def test_same_key_with_different_content_is_409(client):
    headers = {**as_role("cliente", user_id=7), "Idempotency-Key": "clave-reintento-002"}
    client.post("/api/v1/orders/", json=order_data(), headers=headers)

    response = client.post(
        "/api/v1/orders/",
        json=order_data(items=[{"ingredient_id": 1, "quantity": 5}]),
        headers=headers,
    )

    assert response.status_code == 409


def test_same_key_from_another_user_creates_separate_order(client):
    key = {"Idempotency-Key": "clave-compartida-03"}
    a = client.post("/api/v1/orders/", json=order_data(), headers={**as_role("cliente", 7), **key})
    b = client.post("/api/v1/orders/", json=order_data(), headers={**as_role("cliente", 8), **key})

    assert a.status_code == b.status_code == 201
    assert a.json()["id"] != b.json()["id"]


def test_short_idempotency_key_is_rejected(client):
    response = client.post(
        "/api/v1/orders/", json=order_data(), headers={"Idempotency-Key": "x"}
    )

    assert response.status_code == 422


def test_without_key_each_post_creates_an_order(client):
    first = create_test_order(client)
    second = create_test_order(client)

    assert first["id"] != second["id"]


# ------------------------------------------------------------ correlación
def test_response_echoes_incoming_request_id(client):
    response = client.post(
        "/api/v1/orders/",
        json=order_data(),
        headers={"X-Request-Id": "ui-corr-0001-abcdef"},
    )

    assert response.headers["X-Request-Id"] == "ui-corr-0001-abcdef"


def test_order_stores_request_id_for_traceability(client):
    response = client.post(
        "/api/v1/orders/",
        json=order_data(),
        headers={"X-Request-Id": "ui-corr-0002-abcdef"},
    )

    assert response.json()["request_id"] == "ui-corr-0002-abcdef"
    fetched = client.get(f"/api/v1/orders/{response.json()['id']}", headers=ADMIN)
    assert fetched.json()["request_id"] == "ui-corr-0002-abcdef"


def test_invalid_request_id_is_replaced_not_trusted(client):
    response = client.get("/api/v1/orders/", headers={**ADMIN, "X-Request-Id": "corto"})

    rid = response.headers["X-Request-Id"]
    assert rid != "corto" and len(rid) == 32


def test_request_id_is_logged_with_caller_and_user(client, caplog):
    import logging

    logger = logging.getLogger("freshbowl.access")
    logger.addHandler(caplog.handler)
    try:
        with caplog.at_level(logging.INFO, logger="freshbowl.access"):
            client.get(
                "/api/v1/orders/mine",
                headers={**as_role("cliente", 7), "X-Request-Id": "ui-corr-0003-abcdef"},
            )
    finally:
        logger.removeHandler(caplog.handler)

    line = next(r.getMessage() for r in caplog.records if "ui-corr-0003-abcdef" in r.getMessage())
    assert "service=orders" in line and "caller=gateway" in line and "user=7" in line
