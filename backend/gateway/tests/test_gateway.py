import httpx

from conftest import make_token
from gateway_service.policies import ACCESS_POLICIES, get_required_roles, resolve_service


def login_as(client, role="administrador", user_id=7):
    client.cookies.set("access_token", make_token(role, user_id))


# ---------------------------------------------------------------- políticas
def test_public_ingredient_route():
    assert get_required_roles("/api/v1/ingredients/", "GET") == []


def test_admin_can_manage_ingredients():
    assert get_required_roles("/api/v1/ingredients/", "POST") == ["administrador"]


def test_orders_require_authorized_role():
    assert get_required_roles("/api/v1/orders/", "GET") == ["administrador", "tecnico"]


def test_guest_can_create_orders_and_payments():
    assert get_required_roles("/api/v1/orders/", "POST") == []
    assert get_required_roles("/api/v1/payments/", "POST") == []


def test_payments_require_authorized_role():
    assert get_required_roles("/api/v1/payments/", "GET") == ["administrador", "tecnico"]


def test_graphql_requires_staff():
    assert get_required_roles("/api/v1/graphql", "POST") == ["administrador", "tecnico"]


def test_unknown_route_has_no_policy():
    assert get_required_roles("/api/v1/unknown/", "GET") is None


def test_every_policy_path_has_a_destination_service():
    for policy in ACCESS_POLICIES:
        assert resolve_service(policy["path"]) is not None


# ------------------------------------------------------------------ estado
def test_gateway_status(client):
    response = client.get("/api/v1/gateway/status")

    assert response.status_code == 200
    assert response.json()["status"] == "active"
    assert "orders" in response.json()["services"]


def test_policies_endpoint_requires_admin(client):
    assert client.get("/api/v1/gateway/policies").status_code == 401

    login_as(client, "tecnico")
    assert client.get("/api/v1/gateway/policies").status_code == 403

    login_as(client, "administrador")
    assert client.get("/api/v1/gateway/policies").status_code == 200


# ------------------------------------------------------------------- proxy
def test_public_route_is_forwarded_to_inventory(client, upstream):
    response = client.get("/api/v1/ingredients/?available=true")

    assert response.status_code == 200
    request = upstream.requests[0]
    assert request.url.host == "127.0.0.1" and request.url.port == 8002
    assert request.url.path == "/api/v1/ingredients/"
    assert request.url.query == b"available=true"


def test_gateway_adds_service_credentials_per_destination(client, upstream):
    client.get("/api/v1/ingredients/")
    client.post("/api/v1/orders/", json={})

    inventory_req, orders_req = upstream.requests
    assert inventory_req.headers["x-service-name"] == "gateway"
    assert inventory_req.headers["x-service-key"] == "k-inventory"
    assert orders_req.headers["x-service-key"] == "k-orders"


def test_each_prefix_goes_to_its_own_service(client, upstream):
    login_as(client, "administrador")

    for path, port in [
        ("/api/v1/auth/me", 8001),
        ("/api/v1/clients/", 8006),
        ("/api/v1/ingredients/", 8002),
        ("/api/v1/orders/", 8003),
        ("/api/v1/payments/", 8004),
        ("/api/v1/graphql", 8005),
    ]:
        upstream.requests.clear()
        client.get(path)
        assert upstream.requests[0].url.port == port, path


def test_protected_route_without_session_is_401_and_not_forwarded(client, upstream):
    response = client.get("/api/v1/orders/")

    assert response.status_code == 401
    assert upstream.requests == []


def test_invalid_token_is_401(client, upstream):
    client.cookies.set("access_token", "token-falso")

    response = client.get("/api/v1/orders/")

    assert response.status_code == 401
    assert upstream.requests == []


def test_token_signed_with_other_secret_is_401(client, upstream):
    client.cookies.set("access_token", make_token(secret="otra-clave-distinta-1234567890-abcdef"))

    assert client.get("/api/v1/orders/").status_code == 401


def test_expired_token_is_401(client):
    client.cookies.set("access_token", make_token(minutes=-5))

    assert client.get("/api/v1/orders/").status_code == 401


def test_wrong_role_is_403_and_not_forwarded(client, upstream):
    login_as(client, "cliente")

    response = client.get("/api/v1/orders/")

    assert response.status_code == 403
    assert upstream.requests == []


def test_authorized_role_forwards_identity(client, upstream):
    login_as(client, "tecnico", user_id=42)

    response = client.get("/api/v1/orders/")

    assert response.status_code == 200
    request = upstream.requests[0]
    assert request.headers["x-user-id"] == "42"
    assert request.headers["x-user-role"] == "tecnico"


def test_client_cannot_spoof_identity_headers(client, upstream):
    client.get(
        "/api/v1/ingredients/",
        headers={
            "X-User-Role": "administrador",
            "X-User-Id": "1",
            "X-Service-Name": "orders",
            "X-Service-Key": "robada",
        },
    )

    request = upstream.requests[0]
    assert "x-user-role" not in request.headers
    assert "x-user-id" not in request.headers
    assert request.headers["x-service-name"] == "gateway"
    assert request.headers["x-service-key"] == "k-inventory"


def test_cookie_is_not_forwarded_to_services(client, upstream):
    login_as(client, "administrador")

    client.get("/api/v1/orders/")

    assert "cookie" not in upstream.requests[0].headers


def test_public_route_ignores_invalid_cookie(client):
    client.cookies.set("access_token", "token-falso")

    assert client.get("/api/v1/ingredients/").status_code == 200


def test_unknown_prefix_is_404(client, upstream):
    response = client.get("/api/v1/inventado/")

    assert response.status_code == 404
    assert upstream.requests == []


def test_method_without_policy_is_denied_by_default(client, upstream):
    login_as(client, "administrador")

    response = client.delete("/api/v1/orders/1")

    assert response.status_code == 403
    assert upstream.requests == []


def test_internal_routes_are_not_exposed(client, upstream):
    response = client.get("/internal/v1/orders/summary")

    assert response.status_code == 404
    assert upstream.requests == []


def test_path_traversal_is_rejected(client, upstream):
    response = client.get("/api/v1/ingredients/../clients/")

    # El cliente de pruebas puede normalizar la ruta; en ambos casos no hay
    # acceso a clients sin sesión
    assert response.status_code in (400, 401, 404)
    assert upstream.requests == []


def test_body_and_status_are_passed_through(client, upstream):
    upstream.handler = lambda request: httpx.Response(
        201, json={"id": 5, "echo": request.content.decode()}
    )

    response = client.post("/api/v1/orders/", json={"a": 1})

    assert response.status_code == 201
    assert response.json()["id"] == 5
    assert '"a"' in response.json()["echo"]


def test_set_cookie_from_auth_reaches_browser(client, upstream):
    upstream.handler = lambda request: httpx.Response(
        200,
        json={"message": "ok"},
        headers={"set-cookie": "access_token=abc; HttpOnly; Path=/"},
    )

    response = client.post("/api/v1/auth/login", json={"email": "a@b.cl", "password": "x"})

    assert "access_token=abc" in response.headers["set-cookie"]
    assert "HttpOnly" in response.headers["set-cookie"]


def test_service_down_returns_502(client, upstream):
    def fail(request):
        raise httpx.ConnectError("no responde")

    upstream.handler = fail

    response = client.get("/api/v1/ingredients/")

    assert response.status_code == 502


def test_service_timeout_returns_504(client, upstream):
    def slow(request):
        raise httpx.ReadTimeout("lento")

    upstream.handler = slow

    assert client.get("/api/v1/ingredients/").status_code == 504


def test_cors_preflight_allows_configured_origin(client):
    response = client.options(
        "/api/v1/orders/",
        headers={
            "Origin": "http://localhost:8080",
            "Access-Control-Request-Method": "POST",
            "Access-Control-Request-Headers": "content-type",
        },
    )

    assert response.status_code == 200
    assert response.headers["access-control-allow-origin"] == "http://localhost:8080"


def test_cors_rejects_unknown_origin(client):
    response = client.options(
        "/api/v1/orders/",
        headers={
            "Origin": "http://sitio-malicioso.com",
            "Access-Control-Request-Method": "POST",
        },
    )

    assert "access-control-allow-origin" not in response.headers


# --------------------------------------------------- pedidos propios (U3)
def test_policy_lets_authenticated_users_reach_own_orders():
    assert get_required_roles("/api/v1/orders/mine", "GET") == [
        "cliente", "tecnico", "administrador",
    ]
    assert get_required_roles("/api/v1/orders/15", "GET") == [
        "cliente", "tecnico", "administrador",
    ]


def test_order_list_stays_staff_only_in_gateway():
    assert get_required_roles("/api/v1/orders/", "GET") == ["administrador", "tecnico"]


def test_client_session_reaches_orders_mine(client, upstream):
    login_as(client, "cliente")

    response = client.get("/api/v1/orders/mine")

    assert response.status_code == 200
    assert upstream.requests[0].url.port == 8003
    assert upstream.requests[0].headers["x-user-role"] == "cliente"


def test_idempotency_key_is_forwarded_to_orders(client, upstream):
    client.post("/api/v1/orders/", json={}, headers={"Idempotency-Key": "clave-reintento-001"})

    assert upstream.requests[0].headers["idempotency-key"] == "clave-reintento-001"


# ------------------------------------------------------------ correlación
def test_gateway_generates_request_id_and_forwards_it(client, upstream):
    response = client.get("/api/v1/ingredients/")

    rid = response.headers["X-Request-Id"]
    assert len(rid) == 32
    assert upstream.requests[0].headers["x-request-id"] == rid


def test_gateway_respects_valid_client_request_id(client, upstream):
    response = client.get("/api/v1/ingredients/", headers={"X-Request-Id": "ui-corr-0100-abcdef"})

    assert response.headers["X-Request-Id"] == "ui-corr-0100-abcdef"
    assert upstream.requests[0].headers["x-request-id"] == "ui-corr-0100-abcdef"


def test_gateway_rejects_forged_request_id(client, upstream):
    response = client.get("/api/v1/ingredients/", headers={"X-Request-Id": "x y;z"})

    assert response.headers["X-Request-Id"] != "x y;z"
    assert upstream.requests[0].headers["x-request-id"] == response.headers["X-Request-Id"]


def test_blocked_request_still_carries_request_id(client):
    response = client.get("/api/v1/orders/")

    assert response.status_code == 401
    assert len(response.headers["X-Request-Id"]) >= 8
