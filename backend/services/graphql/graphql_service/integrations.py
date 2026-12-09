"""Clientes HTTP asíncronos hacia los servicios que GraphQL agrega."""
import httpx

from fb_common.http_client import ServiceUnavailable, build_async_client

from graphql_service.config import settings


class InventoryClient:
    def __init__(self, http: httpx.AsyncClient):
        self.http = http

    async def list_available(self) -> list[dict]:
        try:
            response = await self.http.get(
                "/api/v1/ingredients/",
                params={"available": "true"},
            )
        except httpx.HTTPError as exc:
            raise ServiceUnavailable("inventory") from exc

        if response.status_code != 200:
            raise ServiceUnavailable("inventory")

        return response.json()


class OrdersClient:
    def __init__(self, http: httpx.AsyncClient):
        self.http = http

    async def list_orders(self) -> list[dict]:
        try:
            response = await self.http.get("/internal/v1/orders/")
        except httpx.HTTPError as exc:
            raise ServiceUnavailable("orders") from exc

        if response.status_code != 200:
            raise ServiceUnavailable("orders")

        return response.json()

    async def summary(self) -> dict:
        try:
            response = await self.http.get("/internal/v1/orders/summary")
        except httpx.HTTPError as exc:
            raise ServiceUnavailable("orders") from exc

        if response.status_code != 200:
            raise ServiceUnavailable("orders")

        return response.json()


_inventory_client = None
_orders_client = None


def get_inventory_client() -> InventoryClient:
    global _inventory_client

    if _inventory_client is None:
        _inventory_client = InventoryClient(
            build_async_client(
                settings.INVENTORY_URL,
                "graphql",
                settings.OUTBOUND_KEYS["inventory"],
            )
        )
    return _inventory_client


def get_orders_client() -> OrdersClient:
    global _orders_client

    if _orders_client is None:
        _orders_client = OrdersClient(
            build_async_client(
                settings.ORDERS_URL,
                "graphql",
                settings.OUTBOUND_KEYS["orders"],
            )
        )
    return _orders_client
