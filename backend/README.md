# Fresh Bowl – Backend (microservicios)

Sistema para un local de ensaladas personalizadas. El backend se compone de **cinco servicios de dominio** (Auth, Clients, Inventory, Orders y Payments), un servicio **GraphQL** de agregación y un **API Gateway**, cada uno como proceso autónomo con sus propios datos y secretos.

```text
Navegador ──► Gateway :8000 ──► auth :8001        (usuarios, sesión)       auth.db
                          ├──► clients :8006     (fichas de clientes)     clients.db
                          ├──► inventory :8002   (ingredientes)            inventory.db
                          ├──► orders :8003 ──► inventory, clients         orders.db
                          ├──► payments :8004 ─► orders                    payments.db
                          └──► graphql :8005 ──► inventory, orders        (sin BD)

                 Vault: un token y una política por servicio
```

El API Gateway es el único punto de entrada externo del backend. Los demás servicios se comunican mediante la red interna de Docker.

## Qué cambió respecto de la entrega anterior

| Observación recibida | Cambio realizado |
|---|---|
| `app.include_router()`: una aplicación modular, no microservicios | Se separaron los dominios en servicios independientes, cada uno con su propio `main.py`, `Dockerfile` y proceso. |
| Los dominios compartían infraestructura de datos | Se estableció una base de datos por servicio, sin claves foráneas entre dominios (`docs/DATA_OWNERSHIP.md`). |
| El Gateway aplicaba políticas dentro de la misma aplicación | Se implementó un API Gateway independiente como proxy inverso, con denegación por defecto. |
| GraphQL accedía directamente a SQLAlchemy | Se implementó un servicio GraphQL sin base de datos propia, que consulta Inventory y Orders mediante HTTP. |
| Vault admitía valores predeterminados de respaldo | Se eliminaron los valores predeterminados para secretos obligatorios. Cada servicio utiliza su propio token y política. |
| El frontend utilizaba datos locales y pedidos simulados | Se conectó el frontend con Inventory, Orders y Payments a través del Gateway. Los pagos continúan funcionando en modo de simulación. |
| Faltaba profundidad en los diagramas UML | Se amplió la documentación con diagramas de componentes, despliegue, clases, secuencias, estados y casos de uso (`docs/UML.md`). |

Se conservaron los modelos, las rutas públicas (`/api/v1/...`), los esquemas y las reglas de negocio existentes cuando correspondía.

## Requisitos previos

Para ejecutar el proyecto se necesita:

- Python 3.
- Docker Desktop.
- Docker Compose.
- Git (para obtener el repositorio).

## Inicio rápido

### Ejecución con Docker

Docker permite iniciar el entorno completo, incluyendo Vault, los servicios del backend y el frontend.

Desde la carpeta `backend`:

```powershell
# Configurar las variables de entorno locales.
# Crear el archivo .env siguiendo las instrucciones
# de docs/DESPLIEGUE.md.

# Construir e iniciar los contenedores.
docker compose up --build -d

# Crear el administrador inicial.
docker compose exec auth python -m auth_service.create_admin

# Comprobar el funcionamiento del entorno.
python scripts/smoke_test.py
```

El frontend queda disponible en:

```text
http://localhost:8080
```

El API Gateway queda disponible en:

```text
http://localhost:8000
```

Para comprobar el funcionamiento del entorno, también se puede ejecutar:

```powershell
python scripts/smoke_test.py
```

### Ejecución sin Docker

Para iniciar el entorno de desarrollo local:

```powershell
python scripts/dev_run.py
```

El API Gateway utiliza:

```text
http://127.0.0.1:8000
```

Esta modalidad requiere que los servicios, Vault, sus secretos y las variables de entorno estén configurados previamente.

### Ejecución de pruebas

Para ejecutar las pruebas automatizadas:

```powershell
python scripts/run_tests.py
```

Las pruebas están organizadas dentro de los directorios de cada servicio.

Para obtener más información sobre la instalación y configuración, consultar `docs/DESPLIEGUE.md`.

**Importante:** el archivo `.env` contiene configuración local y secretos. No debe publicarse en GitHub ni compartirse.

## Documentación (`docs/`)

| Documento | Contenido |
|---|---|
| `ADR-003-microservicios.md` | Decisión de arquitectura y alternativas. |
| `UML.md` | Diagramas UML. |
| `DATA_OWNERSHIP.md` | Propiedad de datos y consistencia. |
| `SECRETOS_VAULT.md` | Gestión y separación de secretos. |
| `API_GATEWAY.md` | Gateway, políticas y fronteras de confianza. |
| `RUTAS_SECRETOS_GRAPHQL.md` | Rutas, secretos y configuración de GraphQL. |
| `AGREGACION_GRAPHQL.md` | Agregación de información mediante GraphQL. |
| `API_CONTRACTS.md` | Contratos públicos e internos. |
| `SISTEMAS_COMPONENTES.md` | Componentes del sistema. |
| `MATRIZ_TRAZABILIDAD.md` | Trazabilidad de requisitos. |
| `DESPLIEGUE.md` | Configuración y ejecución del proyecto. |
| `ADR-001`, `ADR-002`, `CLASIFICACION_DATOS.md`, `STAKEHOLDERS_PERMISOS.md` | Decisiones arquitectónicas y documentación complementaria. |

## Roles

El sistema contempla los siguientes perfiles:

- **Cliente:** puede registrarse y realizar pedidos.
- **Técnico:** puede gestionar pedidos, pagos y consultar información mediante GraphQL.
- **Administrador:** dispone de las funciones anteriores y puede gestionar ingredientes y clientes.

Los permisos efectivos dependen de las políticas de autorización implementadas en cada servicio.

## Unidad 3: integración frontend–backend y validación

| Tema | Qué hay ahora |
|---|---|
| Servicios | `auth` (usuarios y sesión, puerto 8001) y `clients` (fichas de clientes, puerto 8006) son procesos y bases de datos separados. |
| Propiedad | Cada pedido guarda `owner_user_id`, obtenido de la sesión validada por el Gateway. `GET /orders/mine` permite consultar los pedidos propios y `GET /orders/{id}` responde 403 si el pedido pertenece a otra persona. |
| Idempotencia | `POST /orders/` acepta `Idempotency-Key`: mismo cliente, misma clave y mismo contenido producen el mismo pedido (200, `Idempotent-Replay: true`); distinto contenido produce 409. |
| Correlación | `X-Request-Id` nace en el navegador, pasa por Gateway y los servicios, aparece en los registros (`request_id=…`) y se guarda en `orders.request_id` y `payments.request_id`. |
| GraphQL | `dashboard.recentOrders → items → ingredient` agrega Orders e Inventory. La profundidad máxima es 3; las consultas que superan ese límite se rechazan. |
| Frontend | Incluye login, registro, «Mis pedidos», panel de administración con GraphQL, aviso de sesión expirada y mensajes diferenciados por tipo de error. |
| Restauración | `python scripts/dev_run.py --reset --seed` permite restablecer las bases locales y crear cuentas por rol (`admin@`, `tecnico@`, `cliente1@`, `cliente2@` + `freshbowl.test`) y un pedido por cliente. |
| Pruebas | `python scripts/run_tests.py` ejecuta las pruebas de backend. `python -m pytest e2e -v` ejecuta las pruebas E2E con Playwright en escritorio y móvil. Consultar `e2e/README.md`. |
| Expediente | Incluye plantillas de inventario, hojas de prueba, registro de ejecución, paquete de evidencias, bitácora, indicadores, matriz de conclusiones e informe en `docs/expediente/`. |

Para crear las cuentas de demostración con Docker:

```powershell
docker