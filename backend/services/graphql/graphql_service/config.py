import os

from fb_common.secrets import SecretsProvider

SERVICE_NAME = "graphql"

secrets = SecretsProvider(SERVICE_NAME)


class Settings:
    APP_NAME = "Fresh Bowl - Servicio GraphQL de agregación"
    APP_VERSION = "2.0.0"

    # Este servicio NO tiene base de datos: solo agrega datos de otros servicios.
    CALLER_KEYS = secrets.get_json("CALLER_KEYS")
    OUTBOUND_KEYS = secrets.get_json("OUTBOUND_KEYS")

    INVENTORY_URL = os.getenv("INVENTORY_URL", "http://127.0.0.1:8002")
    ORDERS_URL = os.getenv("ORDERS_URL", "http://127.0.0.1:8003")

    # Límites contra consultas abusivas
    MAX_QUERY_DEPTH = int(os.getenv("GRAPHQL_MAX_DEPTH", "3"))
    MAX_ALIASES = int(os.getenv("GRAPHQL_MAX_ALIASES", "10"))


settings = Settings()
