"""Crea un usuario administrador.

Interactivo:   python -m identity_service.create_admin
Con Docker:    docker compose exec identity python -m identity_service.create_admin
Automático:    python -m identity_service.create_admin --name X --email a@b.cl --password ...
"""
import argparse
import getpass

from identity_service.auth.models import User
from identity_service.database import Base, SessionLocal, engine
from identity_service.security import hash_password


def create_admin(name=None, email=None, password=None) -> bool:
    Base.metadata.create_all(bind=engine)

    name = (name or input("Nombre del administrador: ")).strip()
    email = (email or input("Correo del administrador: ")).strip().lower()
    password = password or getpass.getpass("Contraseña: ")

    if len(name) < 2:
        print("El nombre debe tener al menos 2 caracteres.")
        return False

    if len(password) < 8:
        print("La contraseña debe tener al menos 8 caracteres.")
        return False

    with SessionLocal() as db:
        if db.query(User).filter(User.email == email).first():
            print("Ya existe un usuario con ese correo.")
            return False

        db.add(
            User(
                full_name=name,
                email=email,
                password_hash=hash_password(password),
                role="administrador",
                active=True,
            )
        )
        db.commit()

    print("Administrador creado correctamente.")
    return True


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--name")
    parser.add_argument("--email")
    parser.add_argument("--password")
    args = parser.parse_args()
    create_admin(args.name, args.email, args.password)
