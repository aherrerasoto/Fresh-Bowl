# Sistemas, componentes y persistencia – Fresh Bowl

## 1. Objetivo

Describir los sistemas que participan, sus responsabilidades, cómo se comunican y qué datos posee cada uno. Los diagramas detallados (componentes, despliegue, clases, secuencias, estados) están en `UML.md`.

## 2. Matriz de sistemas

| Sistema | Responsabilidad | Tecnología | Datos propios | Se comunica con |
|---|---|---|---|---|
| Frontend | Catálogo, carrito, login, mis pedidos, panel admin (GraphQL), manejo de sesión expirada | HTML, CSS, JS, Bootstrap | — | Gateway (HTTP) |
| **API Gateway** (proceso propio) | Validar sesión JWT, aplicar políticas, reenviar | FastAPI + httpx | — | Todos los servicios |
| **Auth** | Registro, login, sesión (cookie JWT), usuarios y roles | FastAPI, SQLAlchemy, Argon2, JWT | `auth.db` | — |
| **Clients** | Fichas de clientes (datos de contacto) | FastAPI, SQLAlchemy | `clients.db` | — |
| **Inventory** | Ingredientes, precios, stock, cotización | FastAPI, SQLAlchemy | `inventory.db` | — |
| **Orders** | Pedidos y sus estados | FastAPI, SQLAlchemy | `orders.db` | Inventory, Clients |
| **Payments** | Pagos (proveedor simulado) | FastAPI, SQLAlchemy | `payments.db` | Orders |
| **GraphQL** | Consultas agregadas | Strawberry | ninguno | Inventory, Orders |
| Vault | Secretos por servicio | HashiCorp Vault | secretos | Todos (lectura de lo propio) |
| Despliegue | Contenedores, redes, volúmenes | Docker Compose | — | — |

## 3. Persistencia

Cada servicio con datos tiene **su propia base SQLite** y su propio volumen Docker. No hay tablas compartidas ni claves foráneas entre servicios. Detalle y matriz de propiedad en `DATA_OWNERSHIP.md`.

## 4. Comunicación

- **Externa:** navegador → Gateway, HTTP/JSON, sesión en cookie HttpOnly.
- **Gateway → servicios:** HTTP con `X-Service-Name`/`X-Service-Key` (clave distinta por servicio destino) e identidad ya validada en `X-User-Id`/`X-User-Role`.
- **Servicio → servicio:** HTTP sobre rutas `/internal/v1/...` con clave propia de cada par; el destino además restringe **qué** llamador puede usar cada ruta.
- **Fallos:** si un servicio del que se depende no responde, el llamador devuelve **503** (o el Gateway 502/504); no se inventan datos.

## 5. Estado de implementación

| Elemento | Estado |
|---|---|
| Servicios independientes (5) + Gateway | Implementados |
| Base de datos por servicio | Implementada |
| Comunicación HTTP entre servicios | Implementada y probada con dobles de prueba |
| GraphQL agregando por HTTP, con límites y permisos por campo | Implementado y probado |
| Secretos Vault por servicio, sin valores por defecto | Implementados; verificación en ejecución real pendiente de registrar (ver `DESPLIEGUE.md`) |
| Docker Compose | Configurado; `docker compose up --build` y `scripts/smoke_test.py` deben ejecutarse y registrarse como evidencia |
| Frontend conectado al backend real | Implementado (catálogo, pedido y pago) |
| Pruebas de carga | Pendiente |
