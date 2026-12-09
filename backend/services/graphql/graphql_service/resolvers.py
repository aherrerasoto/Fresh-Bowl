"""Resolvers: obtienen los datos llamando por HTTP a cada servicio dueño."""
import asyncio


async def get_ingredients_data(inventory) -> list[dict]:
    ingredients = await inventory.list_available()

    return [
        {
            "id": item["id"],
            "name": item["name"],
            "category": item["category"],
            "price": item["price"],
            "stock": item["stock"],
        }
        for item in ingredients
    ]


async def get_orders_data(orders) -> list[dict]:
    data = await orders.list_orders()

    return [
        {
            "id": order["id"],
            "customer_name": order["customer_name"],
            "status": order["status"],
            "delivery_method": order["delivery_method"],
            "total": order["total"],
            "request_id": order.get("request_id"),
            "items": [
                {
                    "ingredient_id": item["ingredient_id"],
                    "ingredient_name": item["ingredient_name"],
                    "quantity": item["quantity"],
                    "subtotal": item["subtotal"],
                }
                for item in order.get("items", [])
            ],
        }
        for order in data
    ]


async def get_dashboard_data(inventory, orders) -> dict:
    # Las dos consultas a servicios distintos se hacen en paralelo
    ingredients, summary = await asyncio.gather(
        inventory.list_available(),
        orders.summary(),
    )

    return {
        "available_ingredients": len(ingredients),
        "total_orders": summary["total_orders"],
        "total_sales": summary["total_sales"],
    }


async def get_recent_orders_data(orders, limit: int) -> list[dict]:
    data = await get_orders_data(orders)
    return data[:limit]  # Orders devuelve del más reciente al más antiguo
