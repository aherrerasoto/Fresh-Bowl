"""Los secretos no tienen valores predeterminados de respaldo."""
import json

import pytest

from fb_common.secrets import SecretsError, SecretsProvider


def test_missing_secret_fails_instead_of_using_default(monkeypatch):
    monkeypatch.delenv("VAULT_ADDR", raising=False)
    monkeypatch.setenv("ALLOW_ENV_SECRETS", "true")
    monkeypatch.delenv("DEMO_JWT_SECRET_KEY", raising=False)

    with pytest.raises(SecretsError):
        SecretsProvider("demo").get("JWT_SECRET_KEY")


def test_env_secrets_are_refused_unless_explicitly_enabled(monkeypatch):
    monkeypatch.delenv("VAULT_ADDR", raising=False)
    monkeypatch.setenv("ALLOW_ENV_SECRETS", "false")
    monkeypatch.setenv("DEMO_JWT_SECRET_KEY", "x")

    with pytest.raises(SecretsError):
        SecretsProvider("demo").get("JWT_SECRET_KEY")


def test_env_secrets_are_namespaced_per_service(monkeypatch):
    monkeypatch.delenv("VAULT_ADDR", raising=False)
    monkeypatch.setenv("ALLOW_ENV_SECRETS", "true")
    monkeypatch.setenv("ORDERS_DATABASE_URL", "sqlite:///orders.db")
    monkeypatch.delenv("PAYMENTS_DATABASE_URL", raising=False)

    assert SecretsProvider("orders").get("DATABASE_URL") == "sqlite:///orders.db"

    with pytest.raises(SecretsError):
        SecretsProvider("payments").get("DATABASE_URL")


def test_vault_failure_does_not_fall_back_to_env(monkeypatch):
    """Si Vault está configurado y falla, el servicio no arranca con variables de entorno."""
    monkeypatch.setenv("VAULT_ADDR", "http://127.0.0.1:1")  # nada escucha aquí
    monkeypatch.setenv("VAULT_TOKEN", "token")
    monkeypatch.setenv("ALLOW_ENV_SECRETS", "true")
    monkeypatch.setenv("DEMO_JWT_SECRET_KEY", "valor-en-entorno")

    with pytest.raises(SecretsError):
        SecretsProvider("demo").get("JWT_SECRET_KEY")


def test_get_json(monkeypatch):
    monkeypatch.delenv("VAULT_ADDR", raising=False)
    monkeypatch.setenv("ALLOW_ENV_SECRETS", "true")
    monkeypatch.setenv("DEMO_KEYS", json.dumps({"a": "1"}))

    assert SecretsProvider("demo").get_json("KEYS") == {"a": "1"}

    monkeypatch.setenv("DEMO_KEYS", "no-es-json")
    with pytest.raises(SecretsError):
        SecretsProvider("demo").get_json("KEYS")
