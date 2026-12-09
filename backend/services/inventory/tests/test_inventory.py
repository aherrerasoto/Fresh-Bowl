from helpers import as_role

ADMIN = as_role("administrador")


def create(client, **overrides):
    data = {
        "name": "Pollo",
        "category": "Proteinas",
        "description": "Pollo a la plancha",
        "price": 1800,
        "stock": 20,
        "available": True,
    }
    data.update(overrides)
    return client.post("/api/v1/ingredients/", json=data, headers=ADMIN)


def test_create_ingredient(client):
    response = create(client)

    assert response.status_code == 201
    assert response.json()["name"] == "Pollo"


def test_create_ingredient_with_image(client):
    response = create(client, image_url="https://example.com/pollo.jpg")

    assert response.status_code == 201
    assert response.json()["image_url"] == "https://example.com/pollo.jpg"


def test_list_ingredients_is_public(client):
    create(client, name="Palta", category="Vegetales", price=1200, stock=10)

    response = client.get("/api/v1/ingredients/")

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_list_filter_by_available(client):
    create(client, name="Palta", available=True)
    create(client, name="Quinoa", available=False)

    response = client.get("/api/v1/ingredients/", params={"available": "true"})

    assert [i["name"] for i in response.json()] == ["Palta"]


def test_get_ingredient(client):
    ingredient_id = create(client, name="Quinoa", category="Extras").json()["id"]

    response = client.get(f"/api/v1/ingredients/{ingredient_id}")

    assert response.status_code == 200
    assert response.json()["name"] == "Quinoa"


def test_update_ingredient(client):
    ingredient_id = create(client, name="Tomate").json()["id"]

    response = client.patch(
        f"/api/v1/ingredients/{ingredient_id}",
        json={"price": 700},
        headers=ADMIN,
    )

    assert response.status_code == 200
    assert response.json()["price"] == 700


def test_deactivate_ingredient(client):
    ingredient_id = create(client, name="Aderezo").json()["id"]

    response = client.delete(f"/api/v1/ingredients/{ingredient_id}", headers=ADMIN)
    assert response.status_code == 200

    detail = client.get(f"/api/v1/ingredients/{ingredient_id}")
    assert detail.status_code == 404


def test_duplicate_ingredient(client):
    assert create(client).status_code == 201
    assert create(client).status_code == 409


def test_negative_price_is_rejected(client):
    response = create(client, name="Inválido", price=-100)

    assert response.status_code == 422


def test_create_ingredient_without_login(client):
    response = client.post(
        "/api/v1/ingredients/",
        json={"name": "Zanahoria", "category": "Vegetales", "price": 500, "stock": 10},
    )

    assert response.status_code == 401


def test_client_role_cannot_create_ingredient(client):
    response = client.post(
        "/api/v1/ingredients/",
        json={"name": "Zanahoria", "category": "Vegetales", "price": 500, "stock": 10},
        headers=as_role("cliente"),
    )

    assert response.status_code == 403
