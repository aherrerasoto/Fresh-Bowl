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


@strawberry.type
class OrderType:
    id: int
    customer_name: str
    status: str
    delivery_method: str
    total: int


@strawberry.type
class DashboardType:
    available_ingredients: int
    total_orders: int
    total_sales: int


@strawberry.type
class Query:
    @strawberry.field(permission_classes=[_role_permission("ingredients")])
    async def ingredients(self, info: Info) -> list[IngredientType]:
        data = await resolvers.get_ingredients_data(info.context["inventory"])
        return [IngredientType(**item) for item in data]

    @strawberry.field(permission_classes=[_role_permission("orders")])
    async def orders(self, info: Info) -> list[OrderType]:
        data = await resolvers.get_orders_data(info.context["orders"])
        return [OrderType(**item) for item in data]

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
