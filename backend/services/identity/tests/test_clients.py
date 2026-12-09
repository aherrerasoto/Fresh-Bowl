from helpers import GATEWAY, ORDERS, as_role

ADMIN = as_role("administrador")


def create_client(client, email="ana@example.com", **extra):
    return client.post(
        "/api/v1/clients/",
        json={"full_name": "Ana Pérez", "email": email, **extra},
        headers=ADMIN,
    )


def test_create_client(client):
    response = create_client(client, phone="+56912345678")

    assert response.status_code == 201
    assert response.json()["full_name"] == "Ana Pérez"
    assert response.json()["email"] == "ana@example.com"


def test_list_clients(client):
    create_client(client)

    response = client.get("/api/v1/clients/", headers=ADMIN)

    assert response.status_code == 200
    assert len(response.json()) == 1


def test_get_client(client):
    client_id = create_client(client).json()["id"]

    response = client.get(f"/api/v1/clients/{client_id}", headers=ADMIN)

    assert response.status_code == 200
    assert response.json()["email"] == "ana@example.com"


def test_update_client(client):
    client_id = create_client(client).json()["id"]

    response = client.patch(
        f"/api/v1/clients/{client_id}",
        json={"full_name": "Ana González"},
        headers=ADMIN,
    )

    assert response.status_code == 200
    assert response.json()["full_name"] == "Ana González"


def test_deactivate_client(client):
    client_id = create_client(client).json()["id"]

    response = client.delete(f"/api/v1/clients/{client_id}", headers=ADMIN)
    assert response.status_code == 200

    get_response = client.get(f"/api/v1/clients/{client_id}", headers=ADMIN)
    assert get_response.status_code == 404


def test_duplicate_email(client):
    assert create_client(client).status_code == 201
    assert create_client(client).status_code == 409


def test_invalid_email(client):
    response = create_client(client, email="correo-invalido")

    assert response.status_code == 422


def test_list_clients_without_login(client):
    response = client.get("/api/v1/clients/")

    assert response.status_code == 401


def test_client_role_cannot_list_clients(client):
    response = client.get("/api/v1/clients/", headers=as_role("cliente"))

    assert response.status_code == 403


def test_technician_cannot_list_clients(client):
    response = client.get("/api/v1/clients/", headers=as_role("tecnico"))

    assert response.status_code == 403


# ----------------------------------------------------------- rutas internas
def test_orders_service_can_check_client(client):
    client_id = create_client(client).json()["id"]

    response = client.get(f"/internal/v1/clients/{client_id}", headers=ORDERS)

    assert response.status_code == 200
    assert response.json() == {"id": client_id, "active": True}


def test_internal_check_unknown_client(client):
    response = client.get("/internal/v1/clients/999", headers=ORDERS)

    assert response.status_code == 404


def test_internal_check_ignores_deactivated_client(client):
    client_id = create_client(client).json()["id"]
    client.delete(f"/api/v1/clients/{client_id}", headers=ADMIN)

    response = client.get(f"/internal/v1/clients/{client_id}", headers=ORDERS)

    assert response.status_code == 404


def test_gateway_cannot_use_internal_route(client):
    response = client.get("/internal/v1/clients/1", headers=GATEWAY)

    assert response.status_code == 403
