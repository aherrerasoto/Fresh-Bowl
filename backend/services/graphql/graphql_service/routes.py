from fastapi import Depends
from strawberry.fastapi import GraphQLRouter

from fb_common.service_auth import Principal, get_principal, require_roles

from graphql_service.integrations import get_inventory_client, get_orders_client
from graphql_service.schema import schema


async def get_graphql_context(
    principal: Principal = Depends(get_principal),
    inventory=Depends(get_inventory_client),
    orders=Depends(get_orders_client),
):
    return {"principal": principal, "inventory": inventory, "orders": orders}


router = GraphQLRouter(
    schema,
    path="/graphql",
    context_getter=get_graphql_context,
    # Defensa en profundidad: el Gateway ya filtra por rol; el servicio también.
    dependencies=[Depends(require_roles("administrador", "tecnico"))],
)
