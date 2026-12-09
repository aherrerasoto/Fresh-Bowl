"""Autenticación entre servicios e identidad propagada por el Gateway.

Cada par (llamador -> destino) tiene su propia clave:
- el destino conoce ``CALLER_KEYS``   = {"<llamador>": "<clave del par>"}
- el llamador conoce ``OUTBOUND_KEYS`` = {"<destino>": "<clave del par>"}

Así, comprometer un servicio no permite hacerse pasar por otro ante terceros.
Los servicios no son accesibles desde fuera de la red interna; aun así rechazan
toda solicitud que no incluya credenciales de servicio válidas.
"""
import hmac
from dataclasses import dataclass
from typing import Optional

from fastapi import HTTPException, Request, status
from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware

SERVICE_NAME_HEADER = "X-Service-Name"
SERVICE_KEY_HEADER = "X-Service-Key"
USER_ID_HEADER = "X-User-Id"
USER_ROLE_HEADER = "X-User-Role"

CALLER_SCOPE_KEY = "fb_caller"


class ServiceAuthMiddleware(BaseHTTPMiddleware):
    """Rechaza solicitudes sin credenciales de servicio válidas."""

    def __init__(self, app, caller_keys: dict, exempt_paths=("/health",)):
        super().__init__(app)
        self.caller_keys = dict(caller_keys)
        self.exempt_paths = set(exempt_paths)

    async def dispatch(self, request: Request, call_next):
        if request.url.path in self.exempt_paths:
            return await call_next(request)

        caller = request.headers.get(SERVICE_NAME_HEADER)
        key = request.headers.get(SERVICE_KEY_HEADER)
        expected = self.caller_keys.get(caller or "")

        if (
            not caller
            or not key
            or expected is None
            or not hmac.compare_digest(expected.encode(), key.encode())
        ):
            return JSONResponse(
                status_code=401,
                content={"detail": "Credenciales de servicio inválidas"},
            )

        request.scope[CALLER_SCOPE_KEY] = caller
        return await call_next(request)


def get_caller(request: Request) -> Optional[str]:
    return request.scope.get(CALLER_SCOPE_KEY)


def require_callers(*allowed_callers: str):
    """Restringe una ruta interna a servicios concretos."""

    def checker(request: Request):
        caller = get_caller(request)

        if caller not in allowed_callers:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="El servicio llamador no tiene permiso para esta operación",
            )
        return caller

    return checker


@dataclass
class Principal:
    user_id: Optional[int]
    role: Optional[str]


def get_principal(request: Request) -> Principal:
    """Identidad del usuario final.

    Solo se acepta cuando la solicitud proviene del Gateway, que es el único
    componente que valida el JWT del usuario.
    """
    if get_caller(request) != "gateway":
        return Principal(user_id=None, role=None)

    role = request.headers.get(USER_ROLE_HEADER)
    raw_id = request.headers.get(USER_ID_HEADER)

    try:
        user_id = int(raw_id) if raw_id else None
    except ValueError:
        user_id = None

    return Principal(user_id=user_id, role=role or None)


def require_roles(*allowed_roles: str):
    def checker(request: Request) -> Principal:
        principal = get_principal(request)

        if not principal.role:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Debe iniciar sesión",
            )

        if principal.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="No tiene permisos para realizar esta operación",
            )
        return principal

    return checker


def require_authenticated():
    return require_roles("cliente", "tecnico", "administrador")
