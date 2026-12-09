import json
import os
import sys
from pathlib import Path

SERVICE_DIR = Path(__file__).resolve().parents[1]
COMMON_DIR = SERVICE_DIR.parents[1] / "common"
sys.path[:0] = [str(SERVICE_DIR), str(COMMON_DIR)]

os.environ.pop("VAULT_ADDR", None)
os.environ["ALLOW_ENV_SECRETS"] = "true"
os.environ["ORDERS_DATABASE_URL"] = "sqlite://"
os.environ["ORDERS_CALLER_KEYS"] = json.dumps(
    {
        "gateway": "gw-test-key",
        "payments": "payments-test-key",
        "graphql": "graphql-test-key",
    }
)
os.environ["ORDERS_OUTBOUND_KEYS"] = json.dumps(
    {"inventory": "out-inventory-key", "identity": "out-identity-key"}
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import create_engine  # noqa: E402
from sqlalchemy.orm import sessionmaker  # noqa: E402
from sqlalchemy.pool import StaticPool  # noqa: E402

from helpers import GATEWAY, FakeIdentity, FakeInventory  # noqa: E402
from orders_service.database import Base, get_db  # noqa: E402
from orders_service.integrations import (  # noqa: E402
    get_identity_client,
    get_inventory_client,
)
from orders_service.main import app  # noqa: E402

test_engine = create_engine(
    "sqlite://",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)

TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def override_get_db():
    db = TestingSessionLocal()
    try:
        yield db
    finally:
        db.close()


@pytest.fixture
def fake_inventory():
    return FakeInventory()


@pytest.fixture
def fake_identity():
    return FakeIdentity()


@pytest.fixture
def client(fake_inventory, fake_identity):
    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_inventory_client] = lambda: fake_inventory
    app.dependency_overrides[get_identity_client] = lambda: fake_identity

    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)

    with TestClient(app, headers=GATEWAY) as test_client:
        yield test_client

    Base.metadata.drop_all(bind=test_engine)
    app.dependency_overrides.clear()
