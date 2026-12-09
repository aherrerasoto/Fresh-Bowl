import os

from fb_common.secrets import SecretsProvider

SERVICE_NAME = "orders"

secrets = SecretsProvider(SERVICE_NAME)


class Settings:
    APP_NAME = "Fresh Bowl - Servicio de pedidos"
    APP_VERSION = "2.0.0"

    # Secretos (solo Vault)
    DATABASE_URL = secrets.get("DATABASE_URL")
    CALLER_KEYS = secrets.get_json("CALLER_KEYS")      # quién puede llamarme
    OUTBOUND_KEYS = secrets.get_json("OUTBOUND_KEYS")  # claves para llamar a otros

    # Direcciones de otros servicios (configuración, no secretos)
    INVENTORY_URL = os.getenv("INVENTORY_URL", "http://127.0.0.1:8002")
    IDENTITY_URL = os.getenv("IDENTITY_URL", "http://127.0.0.1:8001")

    # Precio base de la ensalada según tamaño (regla de negocio de Orders)
    SIZE_PRICES = {"normal": 5500, "grande": 7500}


settings = Settings()
