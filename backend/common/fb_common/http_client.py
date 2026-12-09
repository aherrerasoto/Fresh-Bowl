"""Clientes HTTP para la comunicación entre servicios."""
import httpx
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from fb_common.observability import (
    propagate_request_id_async,
    propagate_request_id_sync,
)
from fb_common.service_auth import SERVICE_KEY_HEADER, SERVICE_NAME_HEADER


class ServiceUnavailable(Exception):
    """Un servicio del que depende la operación no respondió correctamente."""

    def __init__(self, service: str):
        super().__init__(service)
        self.service = service


def client_kwargs(base_url: str, caller: str, key: str, timeout: float = 5.0) -> dict:
    return {
        "base_url": base_url,
        "headers": {SERVICE_NAME_HEADER: caller, SERVICE_KEY_HEADER: key},
        "timeout": timeout,
    }


def build_sync_client(base_url: str, caller: str, key: str, timeout: float = 5.0):
    return httpx.Client(
        **client_kwargs(base_url, caller, key, timeout),
        event_hooks={"request": [propagate_request_id_sync]},
    )


def build_async_client(base_url: str, caller: str, key: str, timeout: float = 5.0):
    return httpx.AsyncClient(
        **client_kwargs(base_url, caller, key, timeout),
        event_hooks={"request": [propagate_request_id_async]},
    )


def error_code(response: httpx.Response):
    """Código de error de negocio devuelto por un servicio (detail.code)."""
    try:
        detail = response.json().get("detail")
    except (ValueError, AttributeError):
        return None

    if isinstance(detail, dict):
        return detail.get("code")
    return None


def register_error_handlers(app: FastAPI):
    @app.exception_handler(ServiceUnavailable)
    async def service_unavailable_handler(request: Request, exc: ServiceUnavailable):
        return JSONResponse(
            status_code=503,
            content={"detail": f"El servicio '{exc.service}' no está disponible"},
        )
