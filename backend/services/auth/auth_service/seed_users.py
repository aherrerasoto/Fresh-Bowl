"""Crea (o restablece) las cuentas de demostración: una por rol.

Pensado para ENTORNOS DE PRUEBA y evidencias: deja el sistema en un estado
conocido para repetir las pruebas. Es idempotente: si la cuenta existe,
restablece su contraseña, rol y estado activo.

    python -m auth_service.seed_users --password "<contraseña de demo>"
    docker compose exec auth python -m auth_service.seed_users --password "..."

La contraseña NO está escrita en el código: se entrega por argumento o por la
variable de entorno SEED_DEMO_PASSWORD.
"""
import argparse
import os
import sys

from auth_service.auth.models import User
from auth_service.database import Base, SessionLocal, engine
from auth_service.security import hash_password

DEMO_USERS = [
    ("Administrador Demo", "admin@freshbowl.test", "administrador"),
    ("Técnico Demo", "tecnico@freshbowl.test", "tecnico"),
    ("Cliente Uno", "cliente1@freshbowl.test", "cliente"),
    ("Cliente Dos", "cliente2@freshbowl.test", "cliente"),
]


def seed_users(password: str) -> list[tuple[str, str, str]]:
    if len(password) < 8:
        raise ValueError("La contraseña debe tener al menos 8 caracteres")

    Base.metadata.create_all(bind=engine)
    password_hash = hash_password(password)

    with SessionLocal() as db:
        for name, email, role in DEMO_USERS:
            user = db.query(User).filter(User.email == email).first()

            if user is None:
                db.add(
                    User(
                        full_name=name,
                        email=email,
                        password_hash=password_hash,
                        role=role,
                        active=True,
                    )
                )
            else:
                user.full_name = name
                user.password_hash = password_hash
                user.role = role
                user.active = True

        db.commit()

    return DEMO_USERS


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--password", default=os.getenv("SEED_DEMO_PASSWORD"))
    args = parser.parse_args()

    if not args.password:
        print("Falta la contraseña: use --password o SEED_DEMO_PASSWORD.")
        return 1

    try:
        users = seed_users(args.password)
    except ValueError as exc:
        print(exc)
        return 1

    for _, email, role in users:
        print(f"  {role:<14} {email}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
