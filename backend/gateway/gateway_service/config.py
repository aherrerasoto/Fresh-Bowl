import os

from fb_common.secrets import SecretsProvider

SERVICE_NAME = "gateway"

secrets = SecretsProvider(SERVICE_NAME)


class Settings:
    APP_NAME = "Fresh Bowl API Gateway"
    APP_VERSION = "2.0.0"

    # Secretos (solo Vault). El Gateway nunca ve las claves de base de datos.
    JWT_SECRET_KEY = secrets.get("JWT_SECRET_KEY")
    OUTBOUND_KEYS = secrets.get_json("OUTBOUND_KEYS")  # una clave por servicio destino

    JWT_ALGORITHM = "HS256"

    # Direcciones de los servicios (red interna)
    SERVICE_URLS = {
        "auth": os.getenv("AUTH_URL", "http://127.0.0.1:8001"),
        "clients": os.getenv("CLIENTS_URL", "http://127.0.0.1:8006"),
        "inventory": os.getenv("INVENTORY_URL", "http://127.0.0.1:8002"),
        "orders": os.getenv("ORDERS_URL", "http://127.0.0.1:8003"),
        "payments": os.getenv("PAYMENTS_URL", "http://127.0.0.1:8004"),
        "graphql": os.getenv("GRAPHQL_URL", "http://127.0.0.1:8005"),
    }

    # Qué servicio atiende cada prefijo externo
    ROUTES = {
        "/api/v1/auth": "auth",
        "/api/v1/clients": "clients",
        "/api/v1/ingredients": "inventory",
        "/api/v1/orders": "orders",
        "/api/v1/payments": "payments",
        "/api/v1/graphql": "graphql",
    }

    ALLOWED_ORIGINS = [
        origin.strip()
        for origin in os.getenv(
            "ALLOWED_ORIGINS",
            "http://127.0.0.1:5500,http://localhost:5500,"
            "http://127.0.0.1:8080,http://localhost:8080",
        ).split(",")
        if origin.strip()
    ]

    UPSTREAM_TIMEOUT = float(os.getenv("UPSTREAM_TIMEOUT", "10"))


settings = Settings()
