"""Levanta los 6 procesos (5 servicios + gateway) en local, sin Docker.

Genera claves aleatorias en memoria (equivalente a lo que hace Vault en
Docker), crea una base de datos SQLite independiente por servicio en
backend/.devdata y deja el gateway en http://127.0.0.1:8000.

    python scripts/dev_run.py            # arranca y espera (Ctrl+C para detener)
"""
import json
import os
import secrets
import subprocess
import sys
import time
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
DATA = BACKEND / ".devdata"
DATA.mkdir(exist_ok=True)

SERVICES = {
    # nombre: (carpeta, paquete, puerto)
    "identity": (BACKEND / "services" / "identity", "identity_service", 8001),
    "inventory": (BACKEND / "services" / "inventory", "inventory_service", 8002),
    "orders": (BACKEND / "services" / "orders", "orders_service", 8003),
    "payments": (BACKEND / "services" / "payments", "payments_service", 8004),
    "graphql": (BACKEND / "services" / "graphql", "graphql_service", 8005),
    "gateway": (BACKEND / "gateway", "gateway_service", 8000),
}

EDGES = [  # (llamador, destino)
    ("gateway", "identity"), ("gateway", "inventory"), ("gateway", "orders"),
    ("gateway", "payments"), ("gateway", "graphql"),
    ("orders", "inventory"), ("orders", "identity"),
    ("payments", "orders"),
    ("graphql", "inventory"), ("graphql", "orders"),
]

jwt_secret = secrets.token_hex(32)
edge_key = {edge: secrets.token_hex(32) for edge in EDGES}


def caller_keys(service):
    return {a: k for (a, b), k in edge_key.items() if b == service}


def outbound_keys(service):
    return {b: k for (a, b), k in edge_key.items() if a == service}


def env_for(name):
    up = name.upper()
    env = dict(os.environ)
    env.pop("VAULT_ADDR", None)
    env["ALLOW_ENV_SECRETS"] = "true"
    env["PYTHONPATH"] = os.pathsep.join([str(BACKEND / "common"), str(SERVICES[name][0])])

    if name in ("identity", "inventory", "orders", "payments"):
        env[f"{up}_DATABASE_URL"] = f"sqlite:///{(DATA / (name + '.db')).as_posix()}"
    if name in ("identity", "gateway"):
        env[f"{up}_JWT_SECRET_KEY"] = jwt_secret
    if name != "gateway":
        env[f"{up}_CALLER_KEYS"] = json.dumps(caller_keys(name))
    if outbound_keys(name):
        env[f"{up}_OUTBOUND_KEYS"] = json.dumps(outbound_keys(name))
    if name == "inventory":
        env["SEED_ON_START"] = "true"
    return env


def main():
    processes = []
    try:
        for name, (folder, package, port) in SERVICES.items():
            processes.append(
                subprocess.Popen(
                    [sys.executable, "-m", "uvicorn", f"{package}.main:app",
                     "--host", "127.0.0.1", "--port", str(port)],
                    cwd=folder,
                    env=env_for(name),
                )
            )
            print(f"[{name}] puerto {port}")

        time.sleep(4)  # esperar a que identity cree sus tablas
        subprocess.run(
            [sys.executable, "-m", "identity_service.create_admin",
             "--name", "Admin", "--email", "admin@freshbowl.cl",
             "--password", "FreshBowl123"],
            cwd=SERVICES["identity"][0],
            env=env_for("identity"),
        )

        print("\nGateway: http://127.0.0.1:8000  (Ctrl+C para detener)")
        print("Crear administrador (otra terminal):")
        print("  cd services/identity  y ejecutar con las mismas variables, o usar Docker.")
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        for process in processes:
            process.terminate()


if __name__ == "__main__":
    main()
