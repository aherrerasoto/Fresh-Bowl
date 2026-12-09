"""Carga inicial del catálogo.

Los ingredientes ya no viven en el frontend: Inventory es su único dueño.
Esta carga solo se ejecuta si la tabla está vacía y SEED_ON_START=true.
"""
import json
from pathlib import Path

from sqlalchemy.orm import Session

from inventory_service.models import Ingredient

SEED_FILE = Path(__file__).with_name("seed_ingredientes.json")


def seed_ingredients(db: Session, default_stock: int = 100) -> int:
    if db.query(Ingredient).count() > 0:
        return 0

    data = json.loads(SEED_FILE.read_text(encoding="utf-8"))

    for item in sorted(data, key=lambda x: x["id"]):
        db.add(
            Ingredient(
                name=item["nombre"],
                category=item["categoria"],
                description=item.get("descripcion"),
                image_url=item.get("imagen"),
                price=item["precio"],
                stock=default_stock,
                available=item.get("disponible", True),
                active=True,
            )
        )

    db.commit()
    return len(data)
