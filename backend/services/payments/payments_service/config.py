import os

from fb_common.secrets import SecretsProvider

SERVICE_NAME = "payments"

secrets = SecretsProvider(SERVICE_NAME)


class Settings:
    APP_NAME = "Fresh Bowl - Servicio de pagos"
    APP_VERSION = "2.0.0"

    DATABASE_URL = secrets.get("DATABASE_URL")
    CALLER_KEYS = secrets.get_json("CALLER_KEYS")
    OUTBOUND_KEYS = secrets.get_json("OUTBOUND_KEYS")

    ORDERS_URL = os.getenv("ORDERS_URL", "http://127.0.0.1:8003")


settings = Settings()
