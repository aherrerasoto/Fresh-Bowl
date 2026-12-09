# Rutas, secretos e integración

## 1. Rutas externas (vía Gateway, prefijo `/api/v1`)

| ID | Método | Ruta | Acceso | Servicio destino |
|---|---|---|---|---|
| R01 | GET | /ingredients/ , /ingredients/{id} | Público | inventory |
| R02 | POST, PATCH, DELETE | /ingredients/... | Administrador | inventory |
| R03 | GET, POST, PATCH, DELETE | /clients/... | Administrador | clients |
| R04 | POST | /orders/ | Público | orders |
| R05 | GET (listado), PATCH | /orders/, /orders/{id}/status | Administrador y técnico | orders |
| R13 | GET | /orders/mine | Cualquier rol autenticado (solo los propios) | orders |
| R14 | GET | /orders/{id} | Autenticado: personal cualquiera; cliente solo el propio (403 si es ajeno) | orders |
| R06 | POST | /payments/ | Público | payments |
| R07 | GET | /payments/... | Administrador y técnico | payments |
| R08 | POST | /auth/register, /auth/login, /auth/logout | Público | auth |
| R09 | GET | /auth/me | Cualquier rol autenticado | auth |
| R10 | GET, POST | /graphql | Administrador y técnico | graphql |
| R11 | GET | /gateway/status | Público | gateway |
| R12 | GET | /gateway/policies | Administrador | gateway |

Todo lo no listado se **deniega** (404 si el prefijo no existe, 403 si no hay política).

## 2. Rutas internas (solo entre servicios; no pasan por el Gateway)

| Ruta | Servicio | Llamadores permitidos | Uso |
|---|---|---|---|
| `POST /internal/v1/ingredients/quote` | inventory | orders | Validar disponibilidad y calcular precios |
| `GET /api/v1/ingredients/?available=true` | inventory | graphql (y gateway) | Listar disponibles |
| `GET /internal/v1/clients/{id}` | clients | orders | Confirmar que el cliente existe y está activo |
| `GET /internal/v1/orders/` | orders | graphql | Listar pedidos |
| `GET /internal/v1/orders/summary` | orders | graphql | Total de pedidos y ventas no canceladas |
| `GET /internal/v1/orders/{id}` | orders | payments, graphql | Leer un pedido |
| `PATCH /internal/v1/orders/{id}/status` | orders | payments | Confirmar el pedido tras el pago |

## 3. Secretos

Resumen; matriz completa, rotación y limitaciones en `SECRETOS_VAULT.md`.

| Referencia | Quién la conoce | Finalidad |
|---|---|---|
| `JWT_SECRET_KEY` | auth (firma), gateway (verifica) | Sesión de usuario |
| `DATABASE_URL` | solo el servicio dueño de esa base | Conexión a su base |
| `CALLER_KEYS` | cada servicio destino | Autenticar a quienes lo llaman |
| `OUTBOUND_KEYS` | cada servicio llamador | Autenticarse ante sus destinos |
| `VAULT_TOKEN_FILE` | cada servicio (token propio) | Leer solo su ruta en Vault |
| `VAULT_ROOT_TOKEN` | solo `vault-init` y el operador | Sembrar secretos (nunca llega a los servicios) |

Ya **no existen valores predeterminados** en el código.

## 4. GraphQL

Endpoint: `POST /api/v1/graphql` (servicio `graphql`, sin base de datos).

| Consulta | Campos | Origen de los datos | Roles |
|---|---|---|---|
| `ingredients` | id, name, category, price, stock | Inventory (HTTP) | administrador, técnico |
| `orders` | id, customerName, status, deliveryMethod, total | Orders (HTTP) | administrador, técnico |
| `dashboard` | availableIngredients, totalOrders, totalSales | Inventory + Orders (HTTP, en paralelo) | administrador, técnico |

- **Permisos por campo** (`FIELD_ROLES` en `schema.py`): hoy los tres coinciden, pero pueden diferenciarse sin tocar los resolvers.
- **Límites:** profundidad máxima 5 y 10 alias por consulta (configurables con `GRAPHQL_MAX_DEPTH`, `GRAPHQL_MAX_ALIASES`). No hay límite de complejidad por costo ni de tasa.
- Si un servicio no responde, GraphQL devuelve un error en `errors` y `data: null`; no entrega cifras parciales inventadas.

## 5. Decisión sobre gRPC

Se mantiene HTTP/JSON; justificación actualizada en `ADR-002-ANALYTICS-GRPC.md`.
