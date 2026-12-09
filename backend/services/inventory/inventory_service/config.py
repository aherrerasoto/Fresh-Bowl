import os

from fb_common.secrets import SecretsProvider

SERVICE_NAME = "inventory"

secrets = SecretsProvider(SERVICE_NAME)


class Settings:
    APP_NAME = "Fresh Bowl - Servicio de inventario"
    APP_VERSION = "2.0.0"

    DATABASE_URL = secrets.get("DATABASE_URL")
    CALLER_KEYS = secrets.get_json("CALLER_KEYS")

    # Carga inicial del catálogo (solo si la tabla está vacía)
    SEED_ON_START = os.getenv("SEED_ON_START", "false").lower() == "true"
    DEFAULT_SEED_STOCK = int(os.getenv("DEFAULT_SEED_STOCK", "100"))


settings = Settings()
