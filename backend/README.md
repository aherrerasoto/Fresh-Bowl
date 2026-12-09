# Fresh Bowl – Backend (microservicios)

Sistema para un local de ensaladas personalizadas. El backend se compone de **cuatro servicios de dominio** (Identity, Inventory, Orders, Payments), un servicio **GraphQL** de agregación y un **API Gateway**, cada uno como proceso autónomo con sus propios datos y secretos.

```text
Navegador ──► Gateway :8000 ──► identity :8001   (usuarios, clientes)      identity.db
                          ├──► inventory :8002  (ingredientes)             inventory.db
                          ├──► orders :8003 ──► inventory, identity        orders.db
                          ├──► payments :8004 ─► orders                    payments.db
                          └──► graphql :8005 ──► inventory, orders         (sin BD)
                 Vault: un token y una política por servicio
```

## Qué cambió respecto de la entrega anterior

| Observación recibida | Cambio |
|---|---|
| `app.include_router()`: una aplicación modular, no microservicios | 5 servicios + Gateway, cada uno con su `main.py`, `Dockerfile` y proceso |
| Dominios comparten infraestructura de datos | Una base por servicio, sin claves foráneas entre dominios (`docs/DATA_OWNERSHIP.md`) |
| Gateway aplicaba políticas dentro de la misma aplicación | Gateway = proxy inverso independiente; deniega por defecto; solo él es accesible desde fuera |
| GraphQL accedía por SQLAlchemy | Servicio GraphQL sin base de datos que llama por HTTP a Inventory y Orders |
| Vault admitía valores predeterminados de respaldo | Sin valores por defecto; falla cerrada; token, política y claves por servicio (`docs/SECRETOS_VAULT.md`) |
| Frontend con datos locales y pedido *dummy* | El frontend consume Inventory, Orders y Payments reales a través del Gateway |
| Falta profundidad en UML | `docs/UML.md`: componentes, despliegue, clases con cardinalidades, secuencias, estados, casos de uso |

Se conservaron los modelos, rutas públicas (`/api/v1/...`), esquemas y reglas de negocio existentes.

## Inicio rápido

```powershell
# Con Docker (entorno completo: Vault + servicios + frontend)
cd backend
copy .env.example .env            # defina VAULT_ROOT_TOKEN
docker compose up --build -d
docker compose exec identity python -m identity_service.create_admin
python scripts/smoke_test.py      # frontend en http://localhost:8080

# Sin Docker
python scripts/dev_run.py         # Gateway en http://127.0.0.1:8000

# Pruebas (cada servicio por separado)
python scripts/run_tests.py
```

Detalle en `docs/DESPLIEGUE.md`.

## Documentación (`docs/`)

| Documento | Contenido |
|---|---|
| `ADR-003-microservicios.md` | Decisión de arquitectura y alternativas |
| `UML.md` | Modelos UML |
| `DATA_OWNERSHIP.md` | Propiedad de datos y consistencia |
| `SECRETOS_VAULT.md` | Secretos diferenciados |
| `API_GATEWAY.md` | Gateway, políticas, fronteras de confianza |
| `RUTAS_SECRETOS_GRAPHQL.md`, `AGREGACION_GRAPHQL.md` | Rutas, secretos y GraphQL |
| `API_CONTRACTS.md` | Contratos públicos e internos |
| `SISTEMAS_COMPONENTES.md`, `MATRIZ_TRAZABILIDAD.md`, `DESPLIEGUE.md` | Componentes, trazabilidad, ejecución |
| `ADR-001`, `ADR-002`, `CLASIFICACION_DATOS.md`, `STAKEHOLDERS_PERMISOS.md` | Decisiones y datos previos (ADR-001/002 actualizados) |

## Roles

Cliente (registro y pedidos), técnico (pedidos, pagos, GraphQL) y administrador (todo lo anterior más ingredientes y clientes).

## Limitaciones conocidas

Ver `docs/DESPLIEGUE.md` §7: SQLite, Vault en modo desarrollo, pago simulado, stock no descontado, consistencia eventual pedido/pago, sin pruebas de carga medidas.
