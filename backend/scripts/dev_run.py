"""Levanta los 7 procesos (6 servicios + gateway) en local, sin Docker.

Genera claves aleatorias en memoria (equivalente a lo que hace Vault en
Docker), crea una base de datos SQLite independiente por servicio en
backend/.devdata y deja el gateway en http://127.0.0.1:8000.

    python scripts/dev_run.py                    # arranca y espera (Ctrl+C para detener)
    python scripts/dev_run.py --seed             # además crea cuentas por rol y pedidos de ejemplo
    python scripts/dev_run.py --reset --seed     # RESTAURAR: borra las bases locales y vuelve a sembrar
"""
import json
import os
import secrets
import signal
import subprocess
import sys
import time
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
DATA = BACKEND / ".devdata"
DATA.mkdir(exist_ok=True)

SERVICES = {
    # nombre: (carpeta, paquete, puerto)
    "auth": (BACKEND / "services" / "auth", "auth_service", 8001),
    "clients": (BACKEND / "services" / "clients", "clients_service", 8006),
    "inventory": (BACKEND / "services" / "inventory", "inventory_service", 8002),
    "orders": (BACKEND / "services" / "orders", "orders_service", 8003),
    "payments": (BACKEND / "services" / "payments", "payments_service", 8004),
    "graphql": (BACKEND / "services" / "graphql", "graphql_service", 8005),
    "gateway": (BACKEND / "gateway", "gateway_service", 8000),
}

EDGES = [  # (llamador, destino)
    ("gateway", "auth"), ("gateway", "clients"), ("gateway", "inventory"), ("gateway", "orders"),
    ("gateway", "payments"), ("gateway", "graphql"),
    ("orders", "inventory"), ("orders", "clients"),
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

    if name in ("auth", "clients", "inventory", "orders", "payments"):
        env[f"{up}_DATABASE_URL"] = f"sqlite:///{(DATA / (name + '.db')).as_posix()}"
    if name in ("auth", "gateway"):
        env[f"{up}_JWT_SECRET_KEY"] = jwt_secret
    if name != "gateway":
        env[f"{up}_CALLER_KEYS"] = json.dumps(caller_keys(name))
    if outbound_keys(name):
        env[f"{up}_OUTBOUND_KEYS"] = json.dumps(outbound_keys(name))
    if name == "inventory":
        env["SEED_ON_START"] = "true"
    return env


DEMO_PASSWORD = os.getenv("SEED_DEMO_PASSWORD", "Demo-Fresh-2026!")  # solo entorno local de pruebas
GATEWAY_URL = "http://127.0.0.1:8000"


def wait_for_gateway(timeout=40):
    import httpx

    limit = time.time() + timeout
    while time.time() < limit:
        try:
            if httpx.get(f"{GATEWAY_URL}/health", timeout=1).status_code == 200:
                return True
        except httpx.HTTPError:
            pass
        time.sleep(0.5)
    return False


def seed_demo():
    """Deja el sistema en un estado conocido: cuentas por rol y pedidos de ejemplo."""
    import httpx

    folder = SERVICES["auth"][0]
    subprocess.run(
        [sys.executable, "-m", "auth_service.seed_users", "--password", DEMO_PASSWORD],
        cwd=folder, env=env_for("auth"), check=True,
    )

    # Un pedido de ejemplo por cada cliente, creado a través del Gateway
    ingredients = httpx.get(f"{GATEWAY_URL}/api/v1/ingredients/?available=true").json()
    chosen = [{"ingredient_id": i["id"], "quantity": 1} for i in ingredients[:3]]

    for number, name in ((1, "Cliente Uno"), (2, "Cliente Dos")):
        with httpx.Client(base_url=f"{GATEWAY_URL}/api/v1") as http:
            login = http.post("/auth/login", json={
                "email": f"cliente{number}@freshbowl.test", "password": DEMO_PASSWORD})
            login.raise_for_status()
            order = http.post(
                "/orders/",
                headers={"Idempotency-Key": f"seed-demo-pedido-cliente-{number}"},
                json={
                    "customer_name": name,
                    "customer_email": f"cliente{number}@freshbowl.test",
                    "customer_phone": "+56911112222",
                    "delivery_method": "retiro",
                    "size": "normal",
                    "items": chosen,
                },
            )
            order.raise_for_status()
            print(f"  pedido #{order.json()['id']} de {name}")

    print("\nCuentas de demostración (contraseña: %s)" % DEMO_PASSWORD)
    for email, role in (("admin", "administrador"), ("tecnico", "tecnico"),
                        ("cliente1", "cliente"), ("cliente2", "cliente")):
        print(f"  {role:<14} {email}@freshbowl.test")


def main():
    args = set(sys.argv[1:])

    # Un SIGTERM (p. ej. desde las pruebas e2e) se trata como Ctrl+C para
    # detener también los servicios hijos y no dejar procesos huérfanos.
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))

    if "--reset" in args:   # restaurar: borra las bases locales (servicios detenidos)
        for db_file in DATA.glob("*.db"):
            db_file.unlink()
        print("Bases de datos locales reiniciadas.")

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

        if "--seed" in args:
            if wait_for_gateway():
                try:
                    seed_demo()
                except Exception as exc:  # noqa: BLE001
                    print(f"No se pudieron crear los datos de demostración: {exc}")
            else:
                print("El Gateway no respondió a tiempo; datos de demostración omitidos.")

        print("\nGateway: http://127.0.0.1:8000  (Ctrl+C para detener)")
        print("Crear administrador propio (otra terminal): cd services/auth y ejecutar")
        print("  python -m auth_service.create_admin con las mismas variables, o usar Docker.")
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        for process in processes:
            process.terminate()


if __name__ == "__main__":
    main()
