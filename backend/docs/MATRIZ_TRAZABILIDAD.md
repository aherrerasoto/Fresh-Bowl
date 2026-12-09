# Matriz de trazabilidad – Fresh Bowl

Relaciona cada requisito con la pantalla del frontend, el servicio que lo atiende y las pruebas que lo verifican. Las pruebas están en `tests/` de cada servicio.

| ID | Requisito | Pantalla | Servicio(s) | Operación | Pruebas |
|---|---|---|---|---|---|
| RF-01 | Ver ingredientes disponibles | Catálogo | Inventory | GET /ingredients/?available=true | inventory/test_inventory.py |
| RF-02 | Consultar un ingrediente | Catálogo | Inventory | GET /ingredients/{id} | inventory/test_inventory.py |
| RF-03 | Personalizar la ensalada (tamaño e ingredientes) | Personalización | Inventory (datos), Frontend (selección) | GET /ingredients/ | inventory/test_inventory.py |
| RF-04 | Carrito con datos de contacto, entrega y método de pago | Carrito | Frontend | — (local hasta confirmar) | — (verificación manual) |
| RF-05 | Registrar el pedido | Confirmación | Orders | POST /orders/ | orders/test_orders.py |
| RF-06 | Validar disponibilidad y stock | Confirmación | Orders → Inventory | POST /internal/v1/ingredients/quote | inventory/test_quote_and_security.py, orders/test_orders.py |
| RF-07 | Total calculado por el backend (base por tamaño + ingredientes) | Confirmación | Orders → Inventory | POST /orders/ | orders/test_orders.py |
| RF-08 | Pagar el pedido | Confirmación | Payments → Orders | POST /payments/ | payments/test_payments.py |
| RF-09 | Evitar pagos duplicados | Confirmación | Payments | POST /payments/ | payments/test_payments.py |
| RF-10 | Impedir pagar pedidos cancelados | Confirmación | Payments → Orders | POST /payments/ | payments/test_payments.py |
| RF-11 | Pedido confirmado tras pago aprobado | Confirmación | Payments → Orders | PATCH /internal/v1/orders/{id}/status | payments/test_payments.py, orders/test_dependencies_and_internal.py |
| RF-12 | Registro e inicio de sesión | Cuenta (login/registro) | Auth | POST /auth/register, /auth/login | auth/test_auth.py; e2e P-02, P-03 |
| RF-13 | Cliente opcional en el pedido | (sin pantalla) | Orders → Clients | GET /internal/v1/clients/{id} | clients/test_clients.py, orders/test_orders.py |
| RF-14 | Dashboard agregado | Panel de administración | GraphQL → Inventory + Orders | POST /graphql | graphql/test_graphql.py; e2e P-06, P-07 |
| RF-15 | Pedidos propios (`/orders/mine`) y denegación de pedido ajeno | Mis pedidos | Orders | GET /orders/mine, GET /orders/{id} | orders/test_orders.py; e2e P-03, P-04 |
| RF-16 | Reintento seguro de la creación de pedido (idempotencia) | Confirmación | Orders | POST /orders/ + Idempotency-Key | orders/test_orders.py; e2e P-11 |
| RF-17 | Manejo de sesión expirada en la interfaz | Cuenta | Frontend, Gateway | cualquiera protegida | e2e P-09, P-09b |
| RNF-05 | Correlación UI → solicitud → traza → dato (`X-Request-Id`) | pie y confirmación | todos | todas | gateway/, orders/, payments/ test_*; e2e P-05 |
| RNF-06 | Límite de profundidad GraphQL (3) | Panel | GraphQL | POST /graphql | graphql/test_graphql.py; e2e P-07 |
| RNF-01 | Sesión y roles en el borde | — | Gateway | todas | gateway/test_gateway.py |
| RNF-02 | Aislamiento: servicios no aceptan llamadas sin credenciales | — | todos | todas | */test_service_auth.py, auth/test_service_auth.py, clients/test_service_auth.py |
| RNF-03 | Secretos sin valores por defecto | — | common | — | gateway/test_secrets.py |
| RNF-04 | Tolerancia a fallos (503/502/504) | — | Orders, Payments, GraphQL, Gateway | — | orders/test_dependencies_and_internal.py, payments/test_payments.py, gateway/test_gateway.py |

## Notas

- El navegador solo envía ingredientes y cantidades; **precios y total los calcula el backend**.
- Desde la Unidad 3 existen las pantallas de login, mis pedidos y panel de administración (GraphQL).
- La evidencia (capturas de `python scripts/run_tests.py`, `scripts/smoke_test.py` y `e2e/evidencias/`) debe generarse al ejecutar el proyecto; ver `docs/expediente/`.
