# Fresh Bowl – Backend (microservicios)

Sistema backend para un local de ensaladas personalizadas. Está compuesto por **cuatro servicios de dominio** (Identity, Inventory, Orders y Payments), un servicio **GraphQL** de agregación y un **API Gateway** independiente. Cada servicio funciona como un proceso autónomo, con responsabilidades, datos y secretos propios.

## Arquitectura

```text
Navegador ──► Gateway :8000 ──► identity :8001   (usuarios, clientes)      identity.db
                           ├──► inventory :8002  (ingredientes)             inventory.db
                           ├──► orders :8003 ──► inventory, identity        orders.db
                           ├──► payments :8004 ─► orders                    payments.db
                           └──► graphql :8005 ──► inventory, orders         (sin BD)

                  Vault: un token y una política por servicio
```

El API Gateway es el único punto de entrada externo del backend. Los demás servicios se comunican mediante la red interna de Docker.

## Qué cambió respecto de la entrega anterior

| Observación recibida | Cambio realizado |
|---|---|
| `app.include_router()`: una aplicación modular, no microservicios | Se separaron los dominios en servicios independientes, cada uno con su propio `main.py`, `Dockerfile` y proceso |
| Los dominios compartían infraestructura de datos | Se estableció una base de datos por servicio, sin claves foráneas entre dominios (`docs/DATA_OWNERSHIP.md`) |
| El Gateway aplicaba políticas dentro de la misma aplicación | Se implementó un API Gateway independiente como proxy inverso, con denegación por defecto |
| GraphQL accedía directamente a SQLAlchemy | Se implementó un servicio GraphQL sin base de datos propia, que consulta Inventory y Orders mediante HTTP |
| Vault admitía valores predeterminados de respaldo | Se eliminaron los valores predeterminados para secretos obligatorios. Cada servicio utiliza su propio token y política |
| El frontend utilizaba datos locales y pedidos simulados | Se conectó el frontend con los servicios de Inventory, Orders y Payments a través del Gateway. Los pagos continúan funcionando en modo de simulación |
| Faltaba profundidad en los diagramas UML | Se amplió la documentación con diagramas de componentes, despliegue, clases, secuencias, estados y casos de uso (`docs/UML.md`) |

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
# Configurar las variables de entorno locales
# Crear el archivo .env siguiendo la configuración
# indicada en la documentación de despliegue.

# Construir e iniciar los contenedores
docker compose up --build -d

# Crear el administrador inicial
docker compose exec identity python -m identity_service.create_admin
```

El frontend queda disponible en:

```text
http://localhost:8080
```

El API Gateway queda disponible en:

```text
http://localhost:8000
```

Para comprobar el funcionamiento del entorno, se puede ejecutar:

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
| `ADR-003-microservicios.md` | Decisión de arquitectura y alternativas |
| `UML.md` | Diagramas UML |
| `DATA_OWNERSHIP.md` | Propiedad de datos y consistencia |
| `SECRETOS_VAULT.md` | Gestión y separación de secretos |
| `API_GATEWAY.md` | Gateway, políticas y fronteras de confianza |
| `RUTAS_SECRETOS_GRAPHQL.md` | Rutas, secretos y configuración de GraphQL |
| `AGREGACION_GRAPHQL.md` | Agregación de información mediante GraphQL |
| `API_CONTRACTS.md` | Contratos públicos e internos |
| `SISTEMAS_COMPONENTES.md` | Componentes del sistema |
| `MATRIZ_TRAZABILIDAD.md` | Trazabilidad de requisitos |
| `DESPLIEGUE.md` | Configuración y ejecución del proyecto |
| `ADR-001`, `ADR-002`, `CLASIFICACION_DATOS.md`, `STAKEHOLDERS_PERMISOS.md` | Decisiones arquitectónicas y documentación complementaria |

## Roles

El sistema contempla los siguientes perfiles:

- **Cliente:** puede registrarse y realizar pedidos.
- **Técnico:** puede gestionar pedidos, pagos y consultar información mediante GraphQL.
- **Administrador:** dispone de las funciones anteriores y puede gestionar ingredientes y clientes.

Los permisos efectivos dependen de las políticas de autorización implementadas en cada servicio.

## Limitaciones conocidas

El proyecto presenta las siguientes limitaciones:

- Se utiliza SQLite como sistema de persistencia.
- Vault funciona en modo de desarrollo.
- Los pagos son simulados y no utilizan una pasarela bancaria real.
- El stock de ingredientes todavía no se descuenta automáticamente.
- La consistencia entre pedidos y pagos es eventual.
- No se han realizado pruebas de carga con métricas de rendimiento.

Para conocer más detalles, consultar la sección de limitaciones de `docs/DESPLIEGUE.md`.
