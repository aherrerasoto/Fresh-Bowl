import json
import os
import sys
from pathlib import Path

SERVICE_DIR = Path(__file__).resolve().parents[1]
COMMON_DIR = SERVICE_DIR.parents[1] / "common"
sys.path[:0] = [str(SERVICE_DIR), str(COMMON_DIR)]

os.environ.pop("VAULT_ADDR", None)
os.environ["ALLOW_ENV_SECRETS"] = "true"
os.environ["GRAPHQL_CALLER_KEYS"] = json.dumps({"gateway": "gw-test-key"})
os.environ["GRAPHQL_OUTBOUND_KEYS"] = json.dumps(
    {"inventory": "out-inventory-key", "orders": "out-orders-key"}
)

import pytest  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402

from graphql_service.integrations import (  # noqa: E402
    get_inventory_client,
    get_orders_client,
)
from graphql_service.main import app  # noqa: E402
from helpers import GATEWAY, FakeInventory, FakeOrders  # noqa: E402


@pytest.fixture
def client():
    app.dependency_overrides[get_inventory_client] = lambda: FakeInventory()
    app.dependency_overrides[get_orders_client] = lambda: FakeOrders()

    with TestClient(app, headers=GATEWAY) as test_client:
        yield test_client

    app.dependency_overrides.clear()
