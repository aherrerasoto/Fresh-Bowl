# Agregación GraphQL entre servicios

## 1. Objetivo

Entregar en **una sola consulta** información que pertenece a servicios distintos, sin que el servicio agregador tenga acceso a sus bases de datos.

## 2. Antes y ahora

| | Antes | Ahora |
|---|---|---|
| Acceso a datos | `resolvers.py` consultaba tablas con SQLAlchemy | Los resolvers llaman por HTTP a los servicios dueños |
| Base de datos | Compartida con el resto del backend | Ninguna |
| Independencia | Un fallo del esquema afectaba a todo | Si Orders cae, solo fallan los campos que lo necesitan |

## 3. Cómo agrega el `dashboard`

```mermaid
flowchart LR
    Q["query dashboard"] --> R["resolver get_dashboard_data"]
    R -- "GET /api/v1/ingredients/?available=true" --> INV["Inventory"]
    R -- "GET /internal/v1/orders/summary" --> ORD["Orders"]
    INV --> A["availableIngredients"]
    ORD --> B["totalOrders, totalSales"]
```

Las dos llamadas se ejecutan en paralelo (`asyncio.gather`). El resumen de Orders se calcula en su propia base (`COUNT` y `SUM` de pedidos no cancelados) para no transferir todos los pedidos.

## 4. Ejemplo

```graphql
{
  dashboard {
    availableIngredients
    totalOrders
    totalSales
  }
}
```

## 5. Seguridad

- El Gateway exige sesión con rol administrador o técnico.
- El servicio GraphQL vuelve a exigirlo y aplica permisos por campo.
- Autentica ante Inventory y Orders con claves propias (`graphql→inventory`, `graphql→orders`); solo puede usar las rutas internas de lectura. No puede modificar pedidos (403).
- Límites de profundidad (5) y alias (10).

## 6. Pendiente

Límite de complejidad por costo, caché de resultados y medición de latencia (ver `ADR-002`).
