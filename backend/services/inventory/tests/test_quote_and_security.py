"""Cotización interna (la usa Orders) y autenticación entre servicios."""
from helpers import GATEWAY, GRAPHQL, ORDERS, as_role

ADMIN = as_role("administrador")


def create(client, name, price, stock, available=True):
    response = client.post(
        "/api/v1/ingredients/",
        json={
            "name": name,
            "category": "Test",
            "price": price,
            "stock": stock,
            "available": available,
        },
        headers=ADMIN,
    )
    return response.json()["id"]


def quote(client, items, headers=ORDERS):
    return client.post(
        "/internal/v1/ingredients/quote",
        json={"items": items},
        headers=headers,
    )


def test_quote_calculates_prices_from_inventory(client):
    pollo = create(client, "Pollo", 1800, 10)
    palta = create(client, "Palta", 1200, 5)

    response = quote(
        client,
        [
            {"ingredient_id": pollo, "quantity": 2},
            {"ingredient_id": palta, "quantity": 1},
        ],
    )

    assert response.status_code == 200
    assert response.json()["total"] == 4800
    assert response.json()["items"][0]["unit_price"] == 1800
    assert response.json()["items"][0]["subtotal"] == 3600


def test_quote_unknown_ingredient(client):
    response = quote(client, [{"ingredient_id": 999, "quantity": 1}])

    assert response.status_code == 404
    assert response.json()["detail"]["code"] == "ingredient_not_found"


def test_quote_unavailable_ingredient(client):
    ingredient_id = create(client, "Salmón", 3000, 5, available=False)

    response = quote(client, [{"ingredient_id": ingredient_id, "quantity": 1}])

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "ingredient_unavailable"


def test_quote_insufficient_stock(client):
    ingredient_id = create(client, "Pollo", 1800, 3)

    response = quote(client, [{"ingredient_id": ingredient_id, "quantity": 4}])

    assert response.status_code == 409
    assert response.json()["detail"]["code"] == "insufficient_stock"


def test_quote_rejects_empty_list(client):
    response = quote(client, [])

    assert response.status_code == 422


def test_gateway_cannot_call_internal_quote(client):
    response = quote(client, [{"ingredient_id": 1, "quantity": 1}], headers=GATEWAY)

    assert response.status_code == 403


def test_other_service_cannot_call_internal_quote(client):
    response = quote(client, [{"ingredient_id": 1, "quantity": 1}], headers=GRAPHQL)

    assert response.status_code == 403


def test_request_without_service_credentials_is_rejected(client):
    response = client.post(
        "/internal/v1/ingredients/quote",
        json={"items": [{"ingredient_id": 1, "quantity": 1}]},
        headers={"X-Service-Name": "", "X-Service-Key": ""},
    )

    assert response.status_code == 401


def test_graphql_service_can_read_available_ingredients(client):
    create(client, "Palta", 1200, 5)

    response = client.get(
        "/api/v1/ingredients/",
        params={"available": "true"},
        headers=GRAPHQL,
    )

    assert response.status_code == 200
    assert len(response.json()) == 1
