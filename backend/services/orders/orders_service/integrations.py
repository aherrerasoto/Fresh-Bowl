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
            response = self.http.post( # Comunicación con Inventory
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


class IdentityClient:
    def __init__(self, http: httpx.Client):
        self.http = http

    def client_exists(self, client_id: int) -> bool:
        try:
            response = self.http.get(f"/internal/v1/clients/{client_id}") # Comunicación con Identity
        except httpx.HTTPError as exc: #Control de fallos
            raise ServiceUnavailable("identity") from exc

        if response.status_code == 200:
            return True

        if response.status_code == 404:
            return False

        raise ServiceUnavailable("identity")


_inventory_client = None
_identity_client = None


def get_inventory_client() -> InventoryClient:
    global _inventory_client

    if _inventory_client is None:
        _inventory_client = InventoryClient(
            build_sync_client(  # Comunicación protegida
                settings.INVENTORY_URL,
                "orders",
                settings.OUTBOUND_KEYS["inventory"],
            )
        )
    return _inventory_client


def get_identity_client() -> IdentityClient:
    global _identity_client

    if _identity_client is None:
        _identity_client = IdentityClient(
            build_sync_client(
                settings.IDENTITY_URL,
                "orders",
                settings.OUTBOUND_KEYS["identity"],
            )
        )
    return _identity_client
