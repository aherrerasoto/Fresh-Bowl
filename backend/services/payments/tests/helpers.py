from fb_common.http_client import ServiceUnavailable

GATEWAY = {"X-Service-Name": "gateway", "X-Service-Key": "gw-test-key"}


def as_role(role, user_id=1):
    return {**GATEWAY, "X-User-Id": str(user_id), "X-User-Role": role}


class FakeOrders:
    """Sustituye al servicio Orders: Payments no accede a su base de datos."""

    def __init__(self):
        self.orders = {1: {"id": 1, "status": "pendiente", "total": 3600}}
        self.confirmed = []

    def get_order(self, order_id):
        return self.orders.get(order_id)

    def confirm_order(self, order_id):
        self.confirmed.append(order_id)
        self.orders[order_id]["status"] = "confirmado"


class DownOrders:
    def get_order(self, order_id):
        raise ServiceUnavailable("orders")

    def confirm_order(self, order_id):
        raise ServiceUnavailable("orders")


class OrdersDownOnConfirm(FakeOrders):
    def confirm_order(self, order_id):
        raise ServiceUnavailable("orders")
