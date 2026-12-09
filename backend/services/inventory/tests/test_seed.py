from inventory_service.models import Ingredient
from inventory_service.seed import seed_ingredients


def test_seed_loads_catalog_once(client, db_session):
    first = seed_ingredients(db_session, default_stock=50)
    second = seed_ingredients(db_session, default_stock=50)

    assert first == 6
    assert second == 0
    assert db_session.query(Ingredient).count() == 6


def test_seed_preserves_catalog_data(client, db_session):
    seed_ingredients(db_session, default_stock=50)

    first = db_session.query(Ingredient).order_by(Ingredient.id).first()

    assert first.name == "Mix de hojas"
    assert first.category == "Bases"
    assert first.image_url
    assert first.stock == 50
