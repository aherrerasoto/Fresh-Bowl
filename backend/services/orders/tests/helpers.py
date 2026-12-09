from fb_common.http_client import ServiceUnavailable

GATEWAY = {"X-Service-Name": "gateway", "X-Service-Key": "gw-test-key"}
PAYMENTS = {"X-Service-Name": "payments", "X-Service-Key": "payments-test-key"}
GRAPHQL = {"X-Service-Name": "graphql", "X-Service-Key": "graphql-test-key"}


def as_role(role, user_id=1):
    return {**GATEWAY, "X-User-Id": str(user_id), "X-User-Role": role}


class FakeInventory:
    """Sustituye al servicio Inventory: Orders no accede a su base de datos."""

    def __init__(self):
        self.catalog = {
            1: {"name": "Pollo", "price": 1800, "stock": 10, "available": True},
            2: {"name": "Palta", "price": 1200, "stock": 5, "available": True},
        }
        self.calls = []

    def quote(self, items):
        self.calls.append(items)
        lines, total = [], 0

        for item in items:
            ingredient = self.catalog.get(item["ingredient_id"])

            if ingredient is None:
                return "ingredient_not_found"
            if not ingredient["available"]:
                return "ingredient_unavailable"
            if ingredient["stock"] < item["quantity"]:
                return "insufficient_stock"

            subtotal = ingredient["price"] * item["quantity"]
            total += subtotal
            lines.append(
                {
                    "ingredient_id": item["ingredient_id"],
                    "ingredient_name": ingredient["name"],
                    "quantity": item["quantity"],
                    "unit_price": ingredient["price"],
                    "subtotal": subtotal,
                }
            )

        return {"items": lines, "total": total}


class FakeIdentity:
    def __init__(self):
        self.clients = {1}

    def client_exists(self, client_id):
        return client_id in self.clients


class DownInventory:
    def quote(self, items):
        raise ServiceUnavailable("inventory")


class DownIdentity:
    def client_exists(self, client_id):
        raise ServiceUnavailable("identity")
