"""Acceso a secretos mediante HashiCorp Vault.

Reglas de diseño:
- Cada servicio lee SOLO su propia ruta: ``secret/freshbowl/<servicio>``,
  con un token de Vault propio cuya política únicamente permite leer esa ruta.
- NO existen valores predeterminados de respaldo. Si falta un secreto, el
  servicio no arranca (falla cerrada).
- Si Vault está configurado (``VAULT_ADDR``) y no responde, el servicio no
  arranca. Nunca se cae silenciosamente a variables de entorno.
- Las variables de entorno solo se aceptan si se declara explícitamente
  ``ALLOW_ENV_SECRETS=true`` (desarrollo local y pruebas automatizadas). En
  ese modo la variable se llama ``<SERVICIO>_<SECRETO>``, por ejemplo
  ``ORDERS_DATABASE_URL``, de modo que dos servicios nunca comparten nombres.
"""
import json
import os
from pathlib import Path


class SecretsError(RuntimeError):
    """No fue posible obtener un secreto obligatorio."""


class SecretsProvider:
    def __init__(self, service: str):
        self.service = service
        self._vault_addr = os.getenv("VAULT_ADDR")
        self._mount_point = os.getenv("VAULT_MOUNT", "secret")
        self._base_path = os.getenv("VAULT_BASE_PATH", "freshbowl")
        self._allow_env = os.getenv("ALLOW_ENV_SECRETS", "false").lower() == "true"
        self._cache = None

    # ------------------------------------------------------------------ Vault
    def _read_token(self) -> str:
        token_file = os.getenv("VAULT_TOKEN_FILE")
        if token_file:
            try:
                return Path(token_file).read_text(encoding="utf-8").strip()
            except OSError as exc:
                raise SecretsError(
                    f"No se pudo leer el token de Vault del servicio '{self.service}'"
                ) from exc

        token = os.getenv("VAULT_TOKEN")
        if not token:
            raise SecretsError(
                f"El servicio '{self.service}' no tiene token de Vault configurado"
            )
        return token

    def _load_from_vault(self) -> dict:
        try:
            import hvac

            client = hvac.Client(
                url=self._vault_addr,
                token=self._read_token(),
                timeout=5,
            )

            if not client.is_authenticated():
                raise SecretsError(
                    f"Vault rechazó el token del servicio '{self.service}'"
                )

            response = client.secrets.kv.v2.read_secret_version(
                path=f"{self._base_path}/{self.service}",
                mount_point=self._mount_point,
                raise_on_deleted_version=True,
            )
            return response["data"]["data"]

        except SecretsError:
            raise
        except Exception as exc:  # hvac / red
            raise SecretsError(
                f"No se pudieron leer los secretos de '{self.service}' desde Vault"
            ) from exc

    # -------------------------------------------------------------------- API
    def get(self, name: str) -> str:
        if self._vault_addr:
            if self._cache is None:
                self._cache = self._load_from_vault()

            if name not in self._cache:
                raise SecretsError(
                    f"El secreto '{name}' no existe en Vault para '{self.service}'"
                )
            return str(self._cache[name])

        if self._allow_env:
            env_name = f"{self.service.upper()}_{name}"
            value = os.getenv(env_name)

            if not value:
                raise SecretsError(f"Falta la variable de entorno {env_name}")
            return value

        raise SecretsError(
            "Vault no está configurado (VAULT_ADDR) y las variables de entorno "
            "no están habilitadas (ALLOW_ENV_SECRETS=true solo para desarrollo)"
        )

    def get_json(self, name: str) -> dict:
        try:
            value = json.loads(self.get(name))
        except json.JSONDecodeError as exc:
            raise SecretsError(f"El secreto '{name}' no es un JSON válido") from exc

        if not isinstance(value, dict):
            raise SecretsError(f"El secreto '{name}' debe ser un objeto JSON")
        return value
