"""Clientes HTTP hacia los servicios de los que depende Orders."""
import httpx

from fb_common.http_client import ServiceUnavailable, build_sync_client, error_code

from orders_service.config import settings


class InventoryClient:
    def __init__(self, http: httpx.Client):
        self.http = http

    def quote(self, items: list[dict]):
        """Pide a Inventory validar y cotizar los ingredientes.

        Devuelve el JSON de la cotización o un código de error de negocio
        (str): ingredient_not_found / ingredient_unavailable / insufficient_stock.
        """
        try:
            response = self.http.post(
                "/internal/v1/ingredients/quote",
                json={"items": items},
            )
        except httpx.HTTPError as exc:
            raise ServiceUnavailable("inventory") from exc

        if response.status_code == 200:
            return response.json()

        code = error_code(response)

        if response.status_code in (404, 409) and code:
            return code

        raise ServiceUnavailable("inventory")


class ClientsClient:
    def __init__(self, http: httpx.Client):
        self.http = http

    def client_exists(self, client_id: int) -> bool:
        try:
            response = self.http.get(f"/internal/v1/clients/{client_id}")
        except httpx.HTTPError as exc:
            raise ServiceUnavailable("clients") from exc

        if response.status_code == 200:
            return True

        if response.status_code == 404:
            return False

        raise ServiceUnavailable("clients")


_inventory_client = None
_clients_client = None


def get_inventory_client() -> InventoryClient:
    global _inventory_client

    if _inventory_client is None:
        _inventory_client = InventoryClient(
            build_sync_client(
                settings.INVENTORY_URL,
                "orders",
                settings.OUTBOUND_KEYS["inventory"],
            )
        )
    return _inventory_client


def get_clients_client() -> ClientsClient:
    global _clients_client

    if _clients_client is None:
        _clients_client = ClientsClient(
            build_sync_client(
                settings.CLIENTS_URL,
                "orders",
                settings.OUTBOUND_KEYS["clients"],
            )
        )
    return _clients_client
