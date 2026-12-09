"""Cliente HTTP hacia el servicio de pedidos."""
import httpx

from fb_common.http_client import ServiceUnavailable, build_sync_client

from payments_service.config import settings


class OrdersClient:
    def __init__(self, http: httpx.Client):
        self.http = http

    def get_order(self, order_id: int):
        """Devuelve el pedido (dict) o None si no existe."""
        try:
            response = self.http.get(f"/internal/v1/orders/{order_id}")
        except httpx.HTTPError as exc:
            raise ServiceUnavailable("orders") from exc

        if response.status_code == 200:
            return response.json()

        if response.status_code == 404:
            return None

        raise ServiceUnavailable("orders")

    def confirm_order(self, order_id: int) -> None:
        try:
            response = self.http.patch(
                f"/internal/v1/orders/{order_id}/status",
                json={"status": "confirmado"},
            )
        except httpx.HTTPError as exc:
            raise ServiceUnavailable("orders") from exc

        if response.status_code != 200:
            raise ServiceUnavailable("orders")


_orders_client = None


def get_orders_client() -> OrdersClient:
    global _orders_client

    if _orders_client is None:
        _orders_client = OrdersClient(
            build_sync_client(
                settings.ORDERS_URL,
                "payments",
                settings.OUTBOUND_KEYS["orders"],
            )
        )
    return _orders_client
