# Pruebas, reproducibilidad y despliegue

## 1. Requisitos

Python 3.13 (para ejecución local) · Docker Desktop (para el entorno completo) · Node no es necesario (el frontend es estático).

## 2. Estructura

```text
backend/
├── common/fb_common/        # solo infraestructura: secretos, auth entre servicios, cliente HTTP
├── gateway/                 # proxy inverso (puerto 8000)
├── services/
│   ├── auth/                # usuarios y sesión (8001)
│   ├── clients/             # fichas de clientes (8006)
│   ├── inventory/           # ingredientes (8002)
│   ├── orders/              # pedidos (8003)
│   ├── payments/            # pagos (8004)
│   └── graphql/             # agregación (8005)
├── vault/init.sh            # políticas, tokens y secretos por servicio
├── docker-compose.yml
├── scripts/                 # run_tests.py, dev_run.py, smoke_test.py
└── docs/
```

Cada servicio tiene `requirements.txt`, `Dockerfile` y `tests/` propios.

## 3. Pruebas automatizadas

Cada servicio se prueba por separado (configuración y base de datos propias). Los servicios vecinos se sustituyen por dobles de prueba, de modo que cada suite verifica el contrato HTTP sin levantar el resto.

```powershell
# instalar dependencias (una vez, en un entorno virtual)
pip install -r services/auth/requirements.txt -r services/clients/requirements.txt -r services/inventory/requirements.txt `
            -r services/orders/requirements.txt -r services/payments/requirements.txt `
            -r services/graphql/requirements.txt -r gateway/requirements.txt

python scripts/run_tests.py          # todas las suites
cd services/orders; python -m pytest # una sola
```

| Suite | Qué verifica |
|---|---|
| gateway | Políticas, denegar por defecto, JWT inválido/expirado/otra clave, suplantación de cabeceras, reenvío por prefijo, claves por servicio, 502/504, CORS, y que Vault no tenga valores por defecto |
| auth | Registro, login, cookie HttpOnly, `/me`, cuentas por rol (seed), rechazo sin credenciales de servicio |
| clients | CRUD de clientes (administrador), ruta interna restringida a orders, rechazo sin credenciales |
| inventory | CRUD, filtros, cotización interna, errores 404/409, restricción de llamadores, carga inicial |
| orders | Creación, precios tomados de Inventory (no del cliente), tamaño, stock, dirección, duplicados, cliente inexistente, 503 si un servicio cae, rutas internas |
| payments | Pago, monto tomado del pedido, duplicados, cancelados, confirmación vía Orders, 503 sin guardar pago |
| graphql | Consultas, agregación de dos servicios, permisos, límites de profundidad/alias, fallo de un servicio |

> **Estado:** estas suites se escribieron al migrar la arquitectura. Antes de entregar hay que ejecutarlas y registrar el resultado real (captura de `python scripts/run_tests.py`); este documento no declara un conteo de pruebas aprobadas.

## 4. Ejecución local sin Docker

```powershell
python scripts/dev_run.py     # levanta los 6 procesos con claves aleatorias en memoria
```

Gateway en `http://127.0.0.1:8000`. Abra `frontend/index.html` con Live Server (puerto 5500 permitido por CORS).

## 5. Ejecución con Docker Compose

```powershell
cd backend
copy .env.example .env        # y reemplace VAULT_ROOT_TOKEN por un valor largo y aleatorio
docker compose up --build -d
docker compose exec auth python -m auth_service.create_admin
python scripts/smoke_test.py  # prueba de humo extremo a extremo
```

- Frontend: `http://localhost:8080` · API: solo a través del Gateway, `http://localhost:8000/api/v1/...` (los servicios internos no publican puertos).
- El catálogo se carga solo (inventory, `SEED_ON_START=true`, solo si la tabla está vacía).
- Cada servicio persiste en su volumen (`auth-data`, `clients-data`, `inventory-data`, `orders-data`, `payments-data`).

`smoke_test.py` comprueba: catálogo desde Inventory, pedido con total calculado por el backend, pago que confirma el pedido en Orders, 401/404 del Gateway, GraphQL agregado y que los puertos de los servicios internos **no** responden desde el host.

## 6. Estado de verificación

| Elemento | Estado |
|---|---|
| Código y pruebas por servicio | Escritos; ejecución y registro pendientes en el equipo del autor |
| `docker compose config` / build / `smoke_test.py` | Pendientes de ejecutar y registrar |
| Persistencia por volúmenes | Por verificar: crear un pedido, `docker compose down` (sin `-v`), `up` y consultar |
| Vault | Por verificar con `docker compose logs vault-init` ("Vault inicializado") |

## 7. Limitaciones conocidas

1. SQLite como base de datos (en producción: PostgreSQL y migraciones).
2. Vault en modo desarrollo, HTTP interno sin TLS.
3. Pago simulado; sin idempotencia ni compensación ante fallos parciales.
4. Stock validado pero no descontado.
5. Sin controles de propiedad (un cliente consultando solo sus pedidos): no existe consulta de pedidos para clientes.
6. Sin limitación de tasa ni protección CSRF adicional.
7. Pruebas de carga sin mediciones.
