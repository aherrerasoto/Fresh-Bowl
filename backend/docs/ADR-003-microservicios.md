# ADR-003: Evolución a microservicios autónomos

- **Estado:** Aceptado. Reemplaza las secciones de ADR-001 y ADR-002 que describían un backend modular único.
- **Proyecto:** Fresh Bowl · **Fecha:** Diciembre de 2026

## 1. Contexto

La evaluación anterior entregó una aplicación FastAPI modular (`app.include_router()`), con una base de datos compartida, un Gateway implementado como middleware dentro de la misma aplicación, GraphQL consultando SQLAlchemy directamente y valores predeterminados de respaldo para los secretos. La retroalimentación pidió una arquitectura distribuida: procesos autónomos, comunicación HTTP, propiedad de datos, secretos diferenciados y GraphQL entre servicios, **sin perder** modelos, rutas ni reglas ya desarrolladas.

## 2. Decisión

Extraer progresivamente los módulos a procesos independientes, conservando sus modelos, rutas, esquemas y reglas:

| Servicio | Contenido original | Puerto | Base de datos |
|---|---|---|---|
| **auth** | `auth` | 8001 | `auth.db` |
| **clients** | `clients` | 8006 | `clients.db` |
| **inventory** | `inventory` | 8002 | `inventory.db` |
| **orders** | `orders` | 8003 | `orders.db` |
| **payments** | `payments` | 8004 | `payments.db` |
| **graphql** | `graphql` | 8005 | ninguna (agrega por HTTP) |
| **gateway** | `gateway` (middleware) | 8000 | ninguna |

Los **cinco servicios de dominio** son Auth, Clients, Inventory, Orders y Payments; GraphQL (agregación) y Gateway (borde) son componentes de infraestructura.

*Por qué Auth y Clients separados (revisión Unidad 3):* Auth guarda credenciales y emite la sesión (dato crítico, solo lo conoce el Gateway por la firma JWT); Clients guarda fichas de contacto que consulta Orders. Tienen ciclos de vida, permisos y llamadores distintos, y la separación permite aislar los secretos: Clients no conoce la clave JWT ni Auth conoce a Orders. Las rutas públicas no cambian.

### 2.1 Decisiones clave

1. **Rutas públicas intactas.** Los servicios exponen las mismas rutas `/api/v1/...`; el frontend y los contratos no cambian.
2. **Comunicación HTTP/JSON** entre servicios mediante rutas internas `/internal/v1/...`, no accesibles desde el Gateway.
3. **Gateway como proxy inverso real** (httpx): valida el JWT, aplica políticas con *denegar por defecto*, elimina cabeceras de identidad enviadas por el cliente y reenvía `X-User-Id`/`X-User-Role` firmadas por su propia clave de servicio.
4. **Una base por servicio, sin claves foráneas entre dominios** (ver `DATA_OWNERSHIP.md`).
5. **Secretos por servicio, sin valores predeterminados** (ver `SECRETOS_VAULT.md`).
6. **Red aislada:** solo el Gateway y el frontend publican puertos.
7. **GraphQL agregador:** sin base de datos; llama a Inventory y Orders; límites de profundidad y alias; permiso por campo.

## 3. Alternativas consideradas

| Alternativa | Motivo de descarte |
|---|---|
| Mantener el monolito modular | No cumple la arquitectura distribuida solicitada. |
| Un servicio por cada módulo (5 de dominio) | Sin frontera de datos real entre Auth y Clients; más complejidad. |
| Mensajería asíncrona (cola) para pedido→pago | Excede el alcance; HTTP síncrono es suficiente para el volumen del caso. |
| JWT validado por cada servicio | Obligaría a repartir la clave de firma a todos; se prefiere validar solo en el Gateway. |

## 4. Consecuencias

**Positivas:** fallos y despliegues aislados; secretos con menor radio de impacto; cada equipo/servicio evoluciona su esquema; la separación de datos es verificable.

**Negativas / riesgos aceptados:**
- Más piezas que operar (6 procesos + Vault).
- Consistencia eventual entre pedido y pago (ver `DATA_OWNERSHIP.md`).
- El Gateway confía en el JWT hasta su expiración (30 min): un usuario desactivado conserva el acceso hasta entonces, salvo en `/auth/me`, que consulta la base. Mitigación: token de vida corta.
- Una caída de Inventory impide crear pedidos (503); Orders no tiene copia local del catálogo.
- Sin trazabilidad distribuida completa: solo se propaga `X-Request-Id`.
