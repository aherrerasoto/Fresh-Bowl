import os

from fb_common.secrets import SecretsProvider

SERVICE_NAME = "identity"

secrets = SecretsProvider(SERVICE_NAME)


class Settings:
    APP_NAME = "Fresh Bowl - Servicio de identidad"
    APP_VERSION = "2.0.0"

    # Secretos (solo desde Vault; sin valores predeterminados)
    DATABASE_URL = secrets.get("DATABASE_URL")
    # La clave de firma JWT solo la conocen identity (firma) y gateway (verifica).
    SECRET_KEY = secrets.get("JWT_SECRET_KEY")
    CALLER_KEYS = secrets.get_json("CALLER_KEYS")

    # Configuración no secreta
    ACCESS_TOKEN_EXPIRE_MINUTES = int(os.getenv("ACCESS_TOKEN_EXPIRE_MINUTES", "30"))
    COOKIE_SECURE = os.getenv("COOKIE_SECURE", "false").lower() == "true"


settings = Settings()
