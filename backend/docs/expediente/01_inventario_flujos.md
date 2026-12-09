# 1. Inventario de flujos, requisitos y criterios de aceptación

## 1.1 Flujos (F)

| ID | Flujo | Actor | Camino técnico | Operación |
|---|---|---|---|---|
| F-01 | Consultar catálogo | Invitado | Frontend → Gateway → Inventory | Pública |
| F-02 | Crear cuenta / iniciar sesión | Invitado | Frontend → Gateway → Auth (cookie HttpOnly) | POST /auth/register, /auth/login |
| F-03 | Comprar: crear pedido y pagar | Invitado o cliente | Frontend → Gateway → Orders → (Clients, Inventory); → Payments → Orders | POST /orders/, POST /payments/ |
| F-04 | Ver mis pedidos | Cliente, técnico, administrador | Frontend → Gateway → Orders | GET /orders/mine |
| F-05 | Consultar un pedido por número (propiedad) | Cliente, personal | Frontend → Gateway → Orders | GET /orders/{id} |
| F-06 | Panel de administración (GraphQL) | Técnico, administrador | Frontend → Gateway → GraphQL → Inventory + Orders | POST /graphql |
| F-07 | Sesión expirada o inválida | Usuario con sesión | Frontend ↔ Gateway (401) | cualquier ruta protegida |
| F-08 | Cerrar sesión | Usuario con sesión | Frontend → Gateway → Auth | POST /auth/logout |
| F-09 | Reintento seguro de un pedido | Cliente / invitado | Frontend → Gateway → Orders | POST /orders/ + Idempotency-Key |
| F-10 | Restaurar datos de demostración | Equipo | scripts/dev_run.py --reset --seed | — |

## 1.2 Requisitos (R)

| ID | Requisito | Dónde se documenta / implementa |
|---|---|---|
| R-01 | Componentes: Gateway, Auth, gestor de secretos, GraphQL y subsistemas privados (inventory, orders, clients, payments), con clients y auth separados | docs/SISTEMAS_COMPONENTES.md |
| R-02 | Secretos diferenciados por servicio, sin valores por defecto | docs/SECRETOS_VAULT.md |
| R-03 | Propiedad: el pedido pertenece a quien lo creó; se deniega el acceso a pedidos ajenos | docs/RUTAS_SECRETOS_GRAPHQL.md (R13, R14) |
| R-04 | Correlación: un ID une pantalla, solicitud, traza de backend y dato guardado | UML §5.5 |
| R-05 | Idempotencia en la operación crítica (crear pedido) | UML §5.4 |
| R-06 | Manejo de sesión expirada en la interfaz | F-07 |
| R-07 | Pantallas reales: login, pedidos propios, panel de administración | frontend/ |
| R-08 | Panel que agrega ≥ 2 subsistemas mediante GraphQL | docs/AGREGACION_GRAPHQL.md |
| R-09 | Límite de profundidad GraphQL con rechazo demostrable | graphql/config.py (3) |
| R-10 | Cuentas por rol y script de restauración | auth_service/seed_users.py, scripts/dev_run.py |
| R-11 | Pruebas end-to-end en escritorio y móvil | e2e/ |

## 1.3 Criterios de aceptación (CA)

| ID | Requisito | Criterio medible | Cómo se comprueba |
|---|---|---|---|
| CA-01 | R-01 | Existen procesos y contenedores separados para gateway, auth, clients, inventory, orders, payments y graphql; Auth y Clients no comparten base de datos | docker compose ps / dev_run (puertos 8000–8006) |
| CA-02 | R-02 | Ningún servicio arranca sin secretos (falla cerrada); cada servicio solo lee su ruta de Vault | gateway/test_secrets.py; vault-init |
| CA-03 | R-03 | Un cliente que pide un pedido ajeno recibe 403; uno inexistente 404; el personal puede ver cualquiera | orders/test_orders.py; e2e P-04 |
| CA-04 | R-03 | `GET /orders/mine` devuelve solo pedidos con owner_user_id = usuario de la sesión | orders/test_orders.py; e2e P-03 |
| CA-05 | R-04 | El `X-Request-Id` enviado por la UI aparece en la respuesta, en los logs de gateway y servicios y en `orders.request_id` | orders/test_orders.py; e2e P-05 |
| CA-06 | R-05 | Dos POST con la misma clave y contenido devuelven el mismo pedido (201 y luego 200) y Inventory se consulta una sola vez; mismo clave con otro contenido → 409 | orders/test_orders.py; e2e P-11 |
| CA-07 | R-06 | Con una cookie ausente, vencida o adulterada la UI muestra «Tu sesión expiró…» y vuelve al login; tras entrar retoma la pantalla | e2e P-09, P-09b |
| CA-08 | R-07 | Login, mis pedidos y panel funcionan contra el Gateway real, sin datos locales | e2e P-02, P-03, P-06 |
| CA-09 | R-08 | El panel muestra datos de Inventory y de Orders obtenidos con una sola consulta GraphQL | graphql/test_graphql.py; e2e P-06 |
| CA-10 | R-09 | Una consulta con profundidad 4 es rechazada y no se ejecuta; la del panel (profundidad 3) funciona | graphql/test_graphql.py; e2e P-07 |
| CA-11 | R-10 | `dev_run.py --reset --seed` deja 1 cuenta de administrador, 1 técnico y 2 clientes, con un pedido por cliente | auth/test_auth.py; e2e (preparación) |
| CA-12 | R-11 | Las pruebas P-01…P-14 corren en 1280×800 y 390×844 y guardan capturas | e2e/test_e2e.py |
