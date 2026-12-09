from helpers import DownOrders, as_role
from graphql_service.integrations import get_orders_client
from graphql_service.main import app

ADMIN = as_role("administrador")
URL = "/api/v1/graphql"


def run(client, query, headers=ADMIN):
    return client.post(URL, json={"query": query}, headers=headers)


def test_graphql_ingredients(client):
    response = run(client, "{ ingredients { id name category price stock } }")

    assert response.status_code == 200
    names = [i["name"] for i in response.json()["data"]["ingredients"]]
    assert names == ["Pollo", "Palta"]


def test_graphql_orders(client):
    response = run(client, "{ orders { id customerName status total } }")

    assert response.status_code == 200
    assert len(response.json()["data"]["orders"]) == 2


def test_graphql_dashboard_aggregates_two_services(client):
    response = run(
        client,
        "{ dashboard { availableIngredients totalOrders totalSales } }",
    )

    assert response.status_code == 200
    assert response.json()["data"]["dashboard"] == {
        "availableIngredients": 2,  # viene de Inventory
        "totalOrders": 2,  # viene de Orders
        "totalSales": 3600,  # viene de Orders
    }


def test_technician_can_query(client):
    response = run(client, "{ orders { id } }", headers=as_role("tecnico"))

    assert response.status_code == 200
    assert response.json()["data"]["orders"]


def test_graphql_requires_authentication(client):
    response = client.post(URL, json={"query": "{ orders { id } }"})

    assert response.status_code == 401


def test_client_role_is_forbidden(client):
    response = run(client, "{ orders { id } }", headers=as_role("cliente"))

    assert response.status_code == 403


def test_nested_query_within_limit_aggregates_orders_and_inventory(client):
    response = run(
        client,
        "{ orders { id items { ingredientName ingredient { name stock } } } }",
    )

    assert response.status_code == 200, response.text
    orders = response.json()["data"]["orders"]
    assert orders[0]["items"][0]["ingredient"] == {"name": "Pollo", "stock": 10}
    assert orders[1]["items"][0]["ingredient"] is None  # ya no está disponible


DEEP_QUERY = (
    "{ dashboard { recentOrders { items { ingredient { name } } } } }"
)


def test_query_deeper_than_limit_is_rejected_and_not_executed(client):
    response = run(client, DEEP_QUERY)

    body = response.json()
    assert body.get("data") is None
    assert "depth" in body["errors"][0]["message"].lower()


def test_dashboard_recent_orders_within_limit(client):
    response = run(client, "{ dashboard { totalOrders recentOrders(limit: 1) { id requestId } } }")

    data = response.json()["data"]["dashboard"]
    assert data["totalOrders"] == 2
    assert data["recentOrders"] == [{"id": 2, "requestId": "ui-corr-0300-abcdef"}]


def test_alias_abuse_is_limited(client):
    aliases = " ".join(f"a{i}: orders {{ id }}" for i in range(30))

    response = run(client, "{ " + aliases + " }")

    assert response.json().get("errors")


def test_orders_service_down_returns_graphql_error(client):
    app.dependency_overrides[get_orders_client] = lambda: DownOrders()

    response = run(client, "{ dashboard { totalOrders } }")

    # GraphQL informa el fallo dentro de "errors"; no se inventan datos
    assert response.json()["data"] is None
    assert response.json()["errors"]
