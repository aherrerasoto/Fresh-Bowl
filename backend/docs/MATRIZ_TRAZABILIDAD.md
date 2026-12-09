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
| RF-12 | Registro e inicio de sesión | (sin pantalla) | Identity | POST /auth/register, /auth/login | identity/test_auth.py |
| RF-13 | Cliente opcional en el pedido | (sin pantalla) | Orders → Identity | GET /internal/v1/clients/{id} | identity/test_clients.py, orders/test_orders.py |
| RF-14 | Dashboard agregado | (sin pantalla de administración) | GraphQL → Inventory + Orders | POST /graphql | graphql/test_graphql.py |
| RNF-01 | Sesión y roles en el borde | — | Gateway | todas | gateway/test_gateway.py |
| RNF-02 | Aislamiento: servicios no aceptan llamadas sin credenciales | — | todos | todas | */test_service_auth.py, identity/test_service_auth.py |
| RNF-03 | Secretos sin valores por defecto | — | common | — | gateway/test_secrets.py |
| RNF-04 | Tolerancia a fallos (503/502/504) | — | Orders, Payments, GraphQL, Gateway | — | orders/test_dependencies_and_internal.py, payments/test_payments.py, gateway/test_gateway.py |

## Notas

- El navegador solo envía ingredientes y cantidades; **precios y total los calcula el backend**.
- La pantalla de administración (RF-14) y de login (RF-12) siguen sin interfaz: se usan vía API/GraphQL.
- La evidencia (capturas de `python scripts/run_tests.py` y `scripts/smoke_test.py`) debe generarse al ejecutar el proyecto.
