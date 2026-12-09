from fastapi.testclient import TestClient

from payments_service.main import app


def test_health_is_public():
    with TestClient(app) as anonymous:
        assert anonymous.get("/health").status_code == 200


def test_payment_request_without_service_credentials_is_rejected():
    with TestClient(app) as anonymous:
        response = anonymous.post(
            "/api/v1/payments/",
            json={"order_id": 1, "payment_method": "tarjeta"},
        )

    assert response.status_code == 401
