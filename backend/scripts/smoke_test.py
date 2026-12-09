"""Prueba de humo contra el stack levantado con Docker Compose.

    docker compose up --build -d
    docker compose exec auth python -m auth_service.create_admin \
        --name Admin --email admin@freshbowl.cl --password FreshBowl123
    python scripts/smoke_test.py

Comprueba el flujo completo a través del Gateway y el aislamiento entre servicios.
"""
import sys

import httpx

GATEWAY = "http://127.0.0.1:8000/api/v1"
ADMIN = {"email": "admin@freshbowl.cl", "password": "FreshBowl123"}
errors = []


def check(label, condition, detail=""):
    print(("OK   " if condition else "FALLA"), label, detail)
    if not condition:
        errors.append(label)


with httpx.Client(timeout=10) as http:
    # 1. Catálogo servido por Inventory (datos del servicio, no del frontend)
    r = http.get(f"{GATEWAY}/ingredients/")
    check("Catálogo desde Inventory", r.status_code == 200 and len(r.json()) >= 6)
    ingredients = r.json()

    # 2. Pedido: Orders consulta precios a Inventory por HTTP
    base = next(i for i in ingredients if i["price"] == 0)
    extra = next(i for i in ingredients if i["price"] > 0)
    r = http.post(f"{GATEWAY}/orders/", json={
        "customer_name": "Ana Pérez", "customer_email": "ana@example.com",
        "customer_phone": "+56912345678", "delivery_method": "retiro", "size": "normal",
        "items": [{"ingredient_id": base["id"], "quantity": 1},
                  {"ingredient_id": extra["id"], "quantity": 1}],
    })
    check("Pedido creado", r.status_code == 201, r.text[:80])
    order = r.json()
    check("Total = base + ingredientes", order.get("total") == 5500 + extra["price"])

    # 3. Pago: Payments consulta y confirma el pedido en Orders por HTTP
    r = http.post(f"{GATEWAY}/payments/", json={"order_id": order["id"], "payment_method": "tarjeta"})
    check("Pago aprobado", r.status_code == 201 and r.json().get("status") == "aprobado", r.text[:80])

    # 4. Seguridad en el Gateway
    check("Pedidos sin sesión -> 401", http.get(f"{GATEWAY}/orders/").status_code == 401)
    check("Ruta inexistente -> 404", http.get(f"{GATEWAY}/inventado/").status_code == 404)

    # 5. Sesión de administrador, pedido confirmado y GraphQL agregado
    r = http.post(f"{GATEWAY}/auth/login", json=ADMIN)
    check("Login administrador", r.status_code == 200, "(¿creó el administrador?)")
    if r.status_code == 200:
        r = http.get(f"{GATEWAY}/orders/{order['id']}")
        check("Pedido confirmado tras el pago", r.json().get("status") == "confirmado")
        r = http.post(f"{GATEWAY}/graphql", json={
            "query": "{ dashboard { availableIngredients totalOrders totalSales } }"})
        check("GraphQL agrega Inventory + Orders",
              r.status_code == 200 and r.json()["data"]["dashboard"]["totalOrders"] >= 1)

    # 6. Los servicios internos NO son accesibles desde el host
    for name, port in [("auth", 8001), ("clients", 8006), ("inventory", 8002), ("orders", 8003),
                       ("payments", 8004), ("graphql", 8005)]:
        try:
            httpx.get(f"http://127.0.0.1:{port}/health", timeout=2)
            check(f"{name} no expuesto al host", False)
        except httpx.HTTPError:
            check(f"{name} no expuesto al host", True)

print()
sys.exit(1 if errors else 0)
