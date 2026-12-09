from helpers import as_role


def user_data():
    return {
        "full_name": "Ana Pérez",
        "email": "ana@example.com",
        "password": "FreshBowl123",
    }


def login(client):
    return client.post(
        "/api/v1/auth/login",
        json={"email": "ana@example.com", "password": "FreshBowl123"},
    )


def test_register_user(client):
    response = client.post("/api/v1/auth/register", json=user_data())

    assert response.status_code == 201
    assert response.json()["email"] == "ana@example.com"
    assert response.json()["role"] == "cliente"
    assert "password_hash" not in response.json()


def test_duplicate_registration(client):
    client.post("/api/v1/auth/register", json=user_data())
    response = client.post("/api/v1/auth/register", json=user_data())

    assert response.status_code == 409


def test_login_user_sets_httponly_cookie(client):
    client.post("/api/v1/auth/register", json=user_data())

    response = login(client)

    assert response.status_code == 200
    assert "access_token" in response.cookies
    assert "httponly" in response.headers["set-cookie"].lower()


def test_login_invalid_password(client):
    client.post("/api/v1/auth/register", json=user_data())

    response = client.post(
        "/api/v1/auth/login",
        json={"email": "ana@example.com", "password": "incorrecta"},
    )

    assert response.status_code == 401


def test_get_profile_with_identity_from_gateway(client):
    client.post("/api/v1/auth/register", json=user_data())
    user = login(client).json()["user"]

    response = client.get(
        "/api/v1/auth/me",
        headers=as_role(user["role"], user["id"]),
    )

    assert response.status_code == 200
    assert response.json()["email"] == "ana@example.com"


def test_get_profile_without_identity(client):
    response = client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_get_profile_of_unknown_user(client):
    response = client.get("/api/v1/auth/me", headers=as_role("cliente", 999))

    assert response.status_code == 401


def test_logout_removes_cookie(client):
    response = client.post("/api/v1/auth/logout")

    assert response.status_code == 200
    assert "access_token" in response.headers["set-cookie"]
