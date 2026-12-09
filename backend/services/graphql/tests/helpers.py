from fb_common.http_client import ServiceUnavailable

GATEWAY = {"X-Service-Name": "gateway", "X-Service-Key": "gw-test-key"}


def as_role(role, user_id=1):
    return {**GATEWAY, "X-User-Id": str(user_id), "X-User-Role": role}


class FakeInventory:
    async def list_available(self):
        return [
            {"id": 1, "name": "Pollo", "category": "Proteinas", "price": 1800, "stock": 10},
            {"id": 2, "name": "Palta", "category": "Vegetales", "price": 1200, "stock": 5},
        ]


class FakeOrders:
    async def list_orders(self):
        return [
            {
                "id": 2,
                "customer_name": "Ana Pérez",
                "status": "pendiente",
                "delivery_method": "retiro",
                "total": 3600,
                "request_id": "ui-corr-0300-abcdef",
                "items": [
                    {"ingredient_id": 1, "ingredient_name": "Pollo", "quantity": 2, "subtotal": 3600},
                ],
            },
            {
                "id": 1,
                "customer_name": "Luis Soto",
                "status": "cancelado",
                "delivery_method": "despacho",
                "total": 1200,
                "request_id": None,
                "items": [
                    {"ingredient_id": 99, "ingredient_name": "Retirado", "quantity": 1, "subtotal": 1200},
                ],
            },
        ]

    async def summary(self):
        return {"total_orders": 2, "total_sales": 3600}


class DownOrders:
    async def list_orders(self):
        raise ServiceUnavailable("orders")

    async def summary(self):
        raise ServiceUnavailable("orders")
