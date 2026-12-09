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


# ------------------------------------------------ cuentas de demostración
def test_seed_creates_one_account_per_role_and_is_idempotent(client, monkeypatch):
    from auth_service import seed_users as seed_module
    from conftest import TestingSessionLocal, test_engine

    monkeypatch.setattr(seed_module, "SessionLocal", TestingSessionLocal)
    monkeypatch.setattr(seed_module, "engine", test_engine)
    DEMO_USERS, seed_users = seed_module.DEMO_USERS, seed_module.seed_users

    seed_users("Clave-de-prueba-1")
    seed_users("Clave-de-prueba-2")   # repetir restablece, no duplica

    roles = {role for _, _, role in DEMO_USERS}
    assert roles == {"administrador", "tecnico", "cliente"}

    for _, email, role in DEMO_USERS:
        response = client.post(
            "/api/v1/auth/login", json={"email": email, "password": "Clave-de-prueba-2"}
        )
        assert response.status_code == 200
        assert response.json()["user"]["role"] == role

    old = client.post(
        "/api/v1/auth/login",
        json={"email": "admin@freshbowl.test", "password": "Clave-de-prueba-1"},
    )
    assert old.status_code == 401
