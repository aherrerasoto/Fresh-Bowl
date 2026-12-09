from typing import Optional

import strawberry
from strawberry.extensions import MaxAliasesLimiter, QueryDepthLimiter
from strawberry.permission import BasePermission
from strawberry.types import Info

from graphql_service import resolvers
from graphql_service.config import settings

# Roles permitidos por campo (permisos diferenciados por consulta)
FIELD_ROLES = {
    "ingredients": ("administrador", "tecnico"),
    "orders": ("administrador", "tecnico"),
    "dashboard": ("administrador", "tecnico"),
}


def _role_permission(field_name: str):
    class FieldPermission(BasePermission):
        message = "No tiene permisos para realizar esta consulta"

        def has_permission(self, source, info: Info, **kwargs) -> bool:
            principal = info.context["principal"]
            return principal.role in FIELD_ROLES[field_name]

    FieldPermission.__name__ = f"Can_{field_name}"
    return FieldPermission


@strawberry.type
class IngredientType:
    id: int
    name: str
    category: str
    price: int
    stock: int


async def _ingredient_index(info: Info) -> dict:
    """Ingredientes de Inventory indexados por id (una sola llamada por consulta)."""
    cache = info.context.setdefault("_ingredient_index", None)

    if cache is None:
        data = await resolvers.get_ingredients_data(info.context["inventory"])
        cache = {item["id"]: item for item in data}
        info.context["_ingredient_index"] = cache

    return cache


@strawberry.type
class OrderItemType:
    ingredient_id: int
    ingredient_name: str
    quantity: int
    subtotal: int

    @strawberry.field
    async def ingredient(self, info: Info) -> Optional[IngredientType]:
        """Dato vivo de Inventory (stock/precio actual); None si ya no está disponible."""
        item = (await _ingredient_index(info)).get(self.ingredient_id)
        return IngredientType(**item) if item else None


@strawberry.type
class OrderType:
    id: int
    customer_name: str
    status: str
    delivery_method: str
    total: int
    request_id: Optional[str]
    items: list[OrderItemType]


@strawberry.type
class DashboardType:
    available_ingredients: int
    total_orders: int
    total_sales: int

    @strawberry.field
    async def recent_orders(self, info: Info, limit: int = 5) -> list[OrderType]:
        limit = max(1, min(limit, 20))
        data = await resolvers.get_recent_orders_data(info.context["orders"], limit)
        return [_to_order_type(item) for item in data]


def _to_order_type(item: dict) -> OrderType:
    return OrderType(
        **{**item, "items": [OrderItemType(**line) for line in item["items"]]}
    )


@strawberry.type
class Query:
    @strawberry.field(permission_classes=[_role_permission("ingredients")])
    async def ingredients(self, info: Info) -> list[IngredientType]:
        data = await resolvers.get_ingredients_data(info.context["inventory"])
        return [IngredientType(**item) for item in data]

    @strawberry.field(permission_classes=[_role_permission("orders")])
    async def orders(self, info: Info) -> list[OrderType]:
        data = await resolvers.get_orders_data(info.context["orders"])
        return [_to_order_type(item) for item in data]

    @strawberry.field(permission_classes=[_role_permission("dashboard")])
    async def dashboard(self, info: Info) -> DashboardType:
        data = await resolvers.get_dashboard_data(
            info.context["inventory"],
            info.context["orders"],
        )
        return DashboardType(**data)


schema = strawberry.Schema(
    query=Query,
    extensions=[
        lambda: QueryDepthLimiter(max_depth=settings.MAX_QUERY_DEPTH),
        lambda: MaxAliasesLimiter(max_alias_count=settings.MAX_ALIASES),
    ],
)
