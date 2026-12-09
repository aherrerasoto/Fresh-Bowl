GATEWAY = {"X-Service-Name": "gateway", "X-Service-Key": "gw-test-key"}
ORDERS = {"X-Service-Name": "orders", "X-Service-Key": "orders-test-key"}
GRAPHQL = {"X-Service-Name": "graphql", "X-Service-Key": "graphql-test-key"}


def as_role(role, user_id=1):
    return {**GATEWAY, "X-User-Id": str(user_id), "X-User-Role": role}
