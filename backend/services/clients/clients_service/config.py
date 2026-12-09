from fb_common.secrets import SecretsProvider

SERVICE_NAME = "clients"

secrets = SecretsProvider(SERVICE_NAME)


class Settings:
    APP_NAME = "Fresh Bowl - Servicio de clientes"
    APP_VERSION = "2.1.0"

    DATABASE_URL = secrets.get("DATABASE_URL")
    CALLER_KEYS = secrets.get_json("CALLER_KEYS")


settings = Settings()
