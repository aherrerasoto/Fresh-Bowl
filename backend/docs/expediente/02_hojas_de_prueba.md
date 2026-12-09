# 2. Hojas de prueba (P)

Estado de cada prueba: **No ejecutado** hasta que el equipo la ejecute y complete el registro (`03_registro_ejecucion.md`). No se registran resultados que no se hayan obtenido.

| ID | Flujo | CA | Pasos | Resultado esperado | Estado |
|---|---|---|---|---|---|
| P-01 | F-01 | CA-08 | Abrir la página y pulsar «Crear mi ensalada» | Se listan ≥ 5 ingredientes cargados desde Inventory | No ejecutado |
| P-02 | F-02 | CA-08 | Ingresar con una contraseña incorrecta | Mensaje «Correo o contraseña incorrectos»; sin sesión | No ejecutado |
| P-03 | F-04 | CA-04 | Entrar como cliente1 y abrir «Mis pedidos» | Solo pedidos propios, con código de seguimiento | No ejecutado |
| P-04 | F-05 | CA-03 | Como cliente1 consultar el pedido #2 (de cliente2), el #9999 y uno propio | 403 «no es suyo»; «no encontrado»; detalle del propio | No ejecutado |
| P-05 | F-03 | CA-05 | Como cliente1 comprar 2 ingredientes | Confirmación con código de seguimiento = `request_id` guardado y visible en Mis pedidos | No ejecutado |
| P-06 | F-06 | CA-09 | Entrar como administrador | 3 indicadores y 2 tablas con datos de Inventory y Orders | No ejecutado |
| P-07 | F-06 | CA-10 | Pulsar «Probar consulta demasiado profunda» | Consulta rechazada (mensaje de profundidad) | No ejecutado |
| P-08 | F-06 | CA-03 | Como cliente1 forzar `POST /graphql` | Sin enlace «Panel»; el Gateway responde 403 | No ejecutado |
| P-09 | F-07 | CA-07 | Borrar la cookie y abrir «Mis pedidos» | Aviso de sesión expirada y formulario de login; al reingresar vuelve a Mis pedidos | No ejecutado |
| P-09b | F-07 | CA-07 | Reemplazar la cookie por un token adulterado | Mismo aviso de sesión expirada | No ejecutado |
| P-10 | F-02 | CA-08 | Cortar la red durante el login | Mensaje de error de conexión (distinto al de credenciales) | No ejecutado |
| P-11 | F-09 | CA-06 | Repetir `POST /orders/` con la misma clave | 201 y luego 200 con `Idempotent-Replay`; 409 si cambia el contenido | No ejecutado |
| P-12 | F-03 | CA-02 | Llamar al Gateway con `X-User-*` falsificados | 401: se ignoran | No ejecutado |
| P-13 | F-06 | CA-03 | Como técnico: abrir panel y `GET /clients/` | Panel sí; clientes 403 | No ejecutado |
| P-14 | F-02 | CA-12 | Abrir login en móvil | Sin desbordamiento horizontal | No ejecutado |
| P-15 | — | CA-01…CA-06 | `python scripts/run_tests.py` (suites backend) | Todas las suites en verde | No ejecutado |
| P-16 | — | CA-01, CA-02 | `docker compose up --build` + `scripts/smoke_test.py` | Servicios sanos; internos no expuestos al host | No ejecutado |
| P-17 | F-10 | CA-11 | `python scripts/dev_run.py --reset --seed` | Cuentas por rol y un pedido por cliente | No ejecutado |

## Precondiciones

- Backend restaurado: `python scripts/dev_run.py --reset --seed` (o `docker compose up --build` y el seed).
- Frontend en `http://127.0.0.1:8080` (o `python -m http.server 8080` dentro de `frontend/`).
- Cuentas: `admin@`, `tecnico@`, `cliente1@`, `cliente2@` + `freshbowl.test`.
- P-01…P-14 se pueden ejecutar de forma automática con `python -m pytest e2e -v` (escritorio y móvil); P-15 con `python scripts/run_tests.py`.
