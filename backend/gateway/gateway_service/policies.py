"""Políticas de acceso del Gateway.

Principio: DENEGAR POR DEFECTO. Una ruta o método sin política explícita no
se reenvía a ningún servicio.

roles == []  -> ruta pública (no requiere sesión)
roles == [..] -> requiere sesión con alguno de esos roles
"""
from gateway_service.config import settings

ACCESS_POLICIES = [
    {"path": "/api/v1/ingredients", "methods": ["GET"], "roles": []},
    {
        "path": "/api/v1/ingredients",
        "methods": ["POST", "PATCH", "DELETE"],
        "roles": ["administrador"],
    },
    {
        "path": "/api/v1/clients",
        "methods": ["GET", "POST", "PATCH", "DELETE"],
        "roles": ["administrador"],
    },
    {"path": "/api/v1/orders", "methods": ["POST"], "roles": []},
    {
        "path": "/api/v1/orders",
        "methods": ["GET", "PATCH"],
        "roles": ["administrador", "tecnico"],
    },
    {"path": "/api/v1/payments", "methods": ["POST"], "roles": []},
    {
        "path": "/api/v1/payments",
        "methods": ["GET"],
        "roles": ["administrador", "tecnico"],
    },
    {
        "path": "/api/v1/auth/me",
        "methods": ["GET"],
        "roles": ["cliente", "tecnico", "administrador"],
    },
    {"path": "/api/v1/auth", "methods": ["POST"], "roles": []},
    {
        "path": "/api/v1/graphql",
        "methods": ["GET", "POST"],
        "roles": ["administrador", "tecnico"],
    },
]


def _matches(path: str, base_path: str) -> bool:
    return path == base_path or path.startswith(base_path + "/")


def get_required_roles(path: str, method: str):
    """Roles exigidos o None si no existe política (se deniega)."""
    for policy in ACCESS_POLICIES:
        if _matches(path, policy["path"]) and method in policy["methods"]:
            return policy["roles"]

    return None


def resolve_service(path: str):
    """Servicio destino de una ruta externa o None si no existe."""
    for prefix, service in settings.ROUTES.items():
        if _matches(path, prefix):
            return service

    return None
