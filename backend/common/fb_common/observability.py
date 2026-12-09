"""Correlación de solicitudes: un X-Request-Id recorre UI -> Gateway -> servicios.

- El Gateway acepta el id enviado por el navegador (si tiene formato válido) o
  genera uno nuevo, y lo devuelve en la respuesta (cabecera X-Request-Id).
- Cada servicio lo toma de la solicitud, lo deja en un ContextVar, lo escribe
  en cada línea de log de acceso y lo reenvía en las llamadas HTTP salientes.
- Los servicios pueden guardarlo junto al dato que crean (p. ej. Order.request_id)
  para unir la evidencia: pantalla -> petición -> traza -> registro en base.
"""
import logging
import re
import sys
import time
import uuid
from contextvars import ContextVar
from typing import Optional

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request

from fb_common.service_auth import CALLER_SCOPE_KEY, USER_ID_HEADER

REQUEST_ID_HEADER = "X-Request-Id"
_VALID_ID = re.compile(r"^[A-Za-z0-9._-]{8,64}$")

request_id_var: ContextVar[Optional[str]] = ContextVar("request_id", default=None)

access_logger = logging.getLogger("freshbowl.access")


def configure_logging() -> None:
    """Línea de log por solicitud a la salida estándar (idempotente)."""
    if access_logger.handlers:
        return
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(asctime)s %(message)s"))
    access_logger.addHandler(handler)
    access_logger.setLevel(logging.INFO)
    access_logger.propagate = False


def new_request_id() -> str:
    return uuid.uuid4().hex


def sanitize_request_id(value: Optional[str]) -> str:
    """Acepta el id del llamador solo si es seguro de registrar; si no, genera uno."""
    if value and _VALID_ID.fullmatch(value):
        return value
    return new_request_id()


def current_request_id() -> Optional[str]:
    return request_id_var.get()


class RequestIdMiddleware(BaseHTTPMiddleware):
    """Asigna/propaga el id de correlación y registra una línea por solicitud.

    Debe añadirse DESPUÉS de ServiceAuthMiddleware (queda más externo) para
    que también quede registrada la causa de un 401 de servicio.
    """

    def __init__(self, app, service_name: str, exempt_paths=("/health",)):
        super().__init__(app)
        self.service_name = service_name
        self.exempt_paths = set(exempt_paths)
        configure_logging()

    async def dispatch(self, request: Request, call_next):
        request_id = sanitize_request_id(request.headers.get(REQUEST_ID_HEADER))
        token = request_id_var.set(request_id)
        started = time.perf_counter()
        status = 500

        try:
            response = await call_next(request)
            status = response.status_code
            response.headers[REQUEST_ID_HEADER] = request_id
            return response
        finally:
            request_id_var.reset(token)

            if request.url.path not in self.exempt_paths:
                caller = request.scope.get(CALLER_SCOPE_KEY, "-")
                user = request.headers.get(USER_ID_HEADER, "-") if caller == "gateway" else "-"
                access_logger.info(
                    "request_id=%s service=%s method=%s path=%s status=%s ms=%.1f caller=%s user=%s",
                    request_id,
                    self.service_name,
                    request.method,
                    request.url.path,
                    status,
                    (time.perf_counter() - started) * 1000,
                    caller,
                    user,
                )


def propagate_request_id_sync(request) -> None:
    """Hook de httpx: agrega el id de la solicitud actual a la llamada saliente."""
    rid = request_id_var.get()
    if rid:
        request.headers[REQUEST_ID_HEADER] = rid


async def propagate_request_id_async(request) -> None:
    propagate_request_id_sync(request)
