import json
import os
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

GATEWAY_DIR = Path(__file__).resolve().parents[1]
COMMON_DIR = GATEWAY_DIR.parent / "common"
sys.path[:0] = [str(GATEWAY_DIR), str(COMMON_DIR)]

os.environ.pop("VAULT_ADDR", None)
os.environ["ALLOW_ENV_SECRETS"] = "true"
os.environ["GATEWAY_JWT_SECRET_KEY"] = "clave-solo-para-pruebas-del-gateway"
os.environ["GATEWAY_OUTBOUND_KEYS"] = json.dumps(
    {
        "auth": "k-auth",
        "clients": "k-clients",
        "inventory": "k-inventory",
        "orders": "k-orders",
        "payments": "k-payments",
        "graphql": "k-graphql",
    }
)

import httpx  # noqa: E402
import jwt  # noqa: E402
import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from gateway_service.main import app  # noqa: E402

SECRET = "clave-solo-para-pruebas-del-gateway"


def make_token(role="administrador", user_id=7, secret=SECRET, minutes=30):
    return jwt.encode(
        {
            "sub": str(user_id),
            "role": role,
            "exp": datetime.now(timezone.utc) + timedelta(minutes=minutes),
        },
        secret,
        algorithm="HS256",
    )


class Upstream:
    """Servicio simulado: registra lo que el Gateway le reenvía."""

    def __init__(self):
        self.requests = []
        self.handler = lambda request: httpx.Response(200, json={"ok": True})

    def __call__(self, request: httpx.Request):
        self.requests.append(request)
        return self.handler(request)


@pytest.fixture
def upstream():
    return Upstream()


@pytest.fixture
def client(upstream):
    app.state.http_client = httpx.AsyncClient(transport=httpx.MockTransport(upstream))

    with TestClient(app) as test_client:
        yield test_client

    app.state.http_client = None
