GATEWAY = {"X-Service-Name": "gateway", "X-Service-Key": "gw-test-key"}
ORDERS = {"X-Service-Name": "orders", "X-Service-Key": "orders-test-key"}


def as_role(role, user_id=1):
    """Cabeceras que el Gateway agrega después de validar el JWT."""
    return {**GATEWAY, "X-User-Id": str(user_id), "X-User-Role": role}
