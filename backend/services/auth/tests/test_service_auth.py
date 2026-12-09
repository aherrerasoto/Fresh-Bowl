def test_health_is_public(anonymous_client):
    response = anonymous_client.get("/health")

    assert response.status_code == 200


def test_request_without_service_credentials_is_rejected(anonymous_client):
    response = anonymous_client.get("/api/v1/auth/me")

    assert response.status_code == 401


def test_wrong_service_key_is_rejected(anonymous_client):
    response = anonymous_client.get(
        "/api/v1/auth/me",
        headers={"X-Service-Name": "gateway", "X-Service-Key": "clave-incorrecta"},
    )

    assert response.status_code == 401


def test_unknown_service_name_is_rejected(anonymous_client):
    response = anonymous_client.get(
        "/api/v1/auth/me",
        headers={"X-Service-Name": "intruso", "X-Service-Key": "gw-test-key"},
    )

    assert response.status_code == 401


def test_user_headers_are_ignored_without_service_credentials(anonymous_client):
    """Un llamador sin credenciales de servicio no puede afirmar ninguna identidad."""
    response = anonymous_client.get(
        "/api/v1/auth/me",
        headers={"X-User-Id": "1", "X-User-Role": "administrador"},
    )

    assert response.status_code == 401
