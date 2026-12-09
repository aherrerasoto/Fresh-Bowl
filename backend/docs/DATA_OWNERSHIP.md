# Propiedad de los datos

Principio: **cada dato tiene un único servicio dueño. Solo el dueño lo lee o escribe en su base de datos; los demás lo piden por HTTP.**

## 1. Matriz de propiedad

| Dato | Dueño | Base de datos | Quién más lo necesita | Cómo lo obtiene |
|---|---|---|---|---|
| Usuarios y contraseñas (hash) | Identity | `identity.db` | Gateway (solo valida el JWT) | No lee datos: verifica la firma del token |
| Clientes | Identity | `identity.db` | Orders | `GET /internal/v1/clients/{id}` |
| Ingredientes, precios, stock | Inventory | `inventory.db` | Orders, GraphQL | `POST /internal/v1/ingredients/quote`, `GET /api/v1/ingredients/` |
| Pedidos e ítems | Orders | `orders.db` | Payments, GraphQL | `GET/PATCH /internal/v1/orders/...` |
| Pagos | Payments | `payments.db` | — | — |
| Indicadores del dashboard | GraphQL (no los guarda) | ninguna | — | Se calculan agregando Inventory y Orders |

## 2. Qué cambió respecto de la versión anterior

| Antes (monolito) | Ahora |
|---|---|
| Una sola `freshbowl.db` compartida | Una base por servicio, con volumen propio |
| `orders.service` leía las tablas `ingredients` y `clients` | Orders pide precios a Inventory y valida clientes en Identity por HTTP |
| `payments.service` leía y modificaba la tabla `orders` | Payments consulta y confirma pedidos mediante la API interna de Orders |
| `graphql/resolvers.py` consultaba SQLAlchemy directamente | GraphQL llama por HTTP a Inventory y Orders; no tiene base de datos |
| Claves foráneas entre dominios | Solo referencias lógicas (`client_id`, `ingredient_id`, `order_id`) |

## 3. Consecuencias de diseño

- **Instantáneas en el pedido:** `OrderItem` guarda `ingredient_name` y `unit_price` al momento de comprar; el historial no depende de que Inventory cambie después.
- **Sin integridad referencial entre servicios:** la base de datos ya no garantiza que `client_id` exista; lo valida Orders al crear el pedido (consulta a Identity). Si el cliente se desactiva después, el pedido conserva la referencia histórica.
- **Consistencia eventual:** crear un pedido y pagarlo son dos operaciones en servicios distintos. Payments confirma el pedido **antes** de guardar el pago; si Orders no responde, devuelve 503 y no registra el pago (evita "pago aprobado con pedido sin confirmar"). Con un proveedor de pagos real habría que añadir idempotencia y compensación (patrón saga).
- **Stock:** Inventory valida que haya stock suficiente al cotizar, pero **no lo descuenta** (comportamiento heredado de la versión anterior). Descontarlo con reserva y liberación al cancelar es una mejora pendiente.
- **Migración:** cada servicio crea sus tablas al iniciar (`create_all`). No se migran datos de la antigua `freshbowl.db`; el catálogo se recarga desde `seed_ingredientes.json`. En producción se usarían migraciones (Alembic) y PostgreSQL.
