# Módulo 9 – Analytics, gRPC y caracterización de carga
## Proyecto Fresh Bowl

## 1. Objetivo

Evaluar la necesidad de incorporar mecanismos de Analytics y comunicación mediante gRPC en el backend de Fresh Bowl.

Además, se define una estrategia para caracterizar el rendimiento de la aplicación y comprobar su comportamiento frente a diferentes niveles de solicitudes.

## 2. Aplicabilidad de Analytics

**Decisión: Analytics sí aplica al proyecto.**

Fresh Bowl necesita consultar información que permita conocer el estado general del negocio, especialmente la disponibilidad de ingredientes, la cantidad de pedidos y las ventas registradas.

Actualmente existe una consulta GraphQL denominada `dashboard`, que obtiene indicadores de los subsistemas Inventory y Orders.

### 2.1 Indicadores disponibles

| Indicador | Descripción | Fuente |
|---|---|---|
| Ingredientes disponibles | Cantidad de ingredientes activos y disponibles | Inventory |
| Total de pedidos | Cantidad total de pedidos registrados | Orders |
| Total de ventas | Suma de los pedidos que no están cancelados | Orders |

Estos indicadores permiten obtener una visión general de la actividad del negocio.

### 2.2 Implementación

La consulta se encuentra implementada en:

`services/graphql/graphql_service/resolvers.py`

La función `get_dashboard_data` llama por HTTP a Inventory y Orders (en paralelo) y construye un resultado que reúne ambos orígenes.

La información se entrega mediante el endpoint:

`POST /api/v1/graphql`

Se trata de una agregación de indicadores básicos. No existe todavía analítica histórica ni visualización de tendencias.

## 3. Decisión sobre gRPC

**Decisión: no se adopta gRPC en esta versión. La decisión se reevaluó tras separar los servicios (ADR-003).**

### 3.1 Justificación (actualizada)

Fresh Bowl ya es una arquitectura distribuida: Orders llama a Inventory e Identity, Payments llama a Orders y GraphQL agrega Inventory y Orders por HTTP. La versión anterior descartaba gRPC porque "no existían microservicios"; **ese argumento ya no aplica**. Se mantiene la decisión por otras razones:

1. **Baja frecuencia y bajo volumen:** una llamada interna por pedido o por pago, no miles por segundo.
2. **Contratos simples ya definidos** con Pydantic/OpenAPI en cada servicio.
3. **Menor costo operativo:** HTTP/JSON se depura con herramientas estándar; gRPC añadiría `.proto`, generación de código y un segundo stack de red y autenticación.
4. **Seguridad ya resuelta** con claves por arista y rutas internas restringidas por llamador.

### 3.2 Condiciones para adoptar gRPC

Volumen interno alto, necesidad de *streaming*, o contratos con muchos clientes de distintos lenguajes. La medición de carga (sección 5) debe respaldar el cambio.

### 3.3 Registro de decisión

| Elemento | Descripción |
|---|---|
| Estado | Aceptado (reevaluado en ADR-003) |
| Contexto | Servicios independientes que se comunican por HTTP |
| Decisión | Mantener HTTP/JSON con claves de servicio por arista |
| Alternativas | gRPC; mensajería asíncrona |
| Consecuencia positiva | Menos complejidad |
| Consecuencia negativa | Mayor latencia y tamaño de mensaje que gRPC; sin contrato binario tipado |

## 4. Analytics en una arquitectura distribuida

El `dashboard` de GraphQL ahora es una **agregación real entre servicios**: `availableIngredients` proviene de Inventory y `totalOrders`/`totalSales` de Orders (`/internal/v1/orders/summary`), consultados en paralelo. El servicio GraphQL no tiene base de datos.

## 5. Caracterización de carga

La caracterización de carga permite evaluar cómo responde el backend cuando recibe distintas cantidades de solicitudes.

Para Fresh Bowl interesa observar especialmente las operaciones de consulta de ingredientes, creación de pedidos y consulta del dashboard.

### 5.1 Operaciones que se deben evaluar

| Operación | Endpoint | Objetivo |
|---|---|---|
| Consulta de ingredientes | `GET /api/v1/ingredients` | Medir el tiempo de respuesta del catálogo |
| Creación de pedidos | `POST /api/v1/orders` | Evaluar el procesamiento de pedidos |
| Consulta GraphQL | `POST /api/v1/graphql` | Evaluar la agregación de información |
| Inicio de sesión | `POST /api/v1/auth/login` | Evaluar el proceso de autenticación |

### 5.2 Métricas

Se consideran las siguientes métricas:

- Latencia promedio: tiempo promedio de respuesta.
- Latencia p95: tiempo dentro del cual se completa el 95 % de las solicitudes.
- Throughput: cantidad de solicitudes procesadas por segundo.
- Tasa de errores: porcentaje de solicitudes que terminan con error.
- Uso de CPU: recursos de procesamiento utilizados.
- Uso de memoria: memoria utilizada durante la prueba.

### 5.3 Escenarios de prueba propuestos

Se propone evaluar el backend con diferentes niveles de concurrencia:

| Escenario | Usuarios concurrentes | Propósito |
|---|---:|---|
| Bajo | 1 | Comprobar el funcionamiento inicial |
| Medio | 5 | Evaluar solicitudes simultáneas moderadas |
| Alto | 10 | Observar el comportamiento con mayor concurrencia |

Cada escenario debe ejecutarse con una duración definida y utilizando datos de prueba controlados.

### 5.4 Estado de las mediciones

Actualmente no se dispone de resultados de una prueba de carga ejecutada y registrada.

Por lo tanto, no se presentan valores de latencia, throughput, CPU o memoria como si hubieran sido medidos.

Las mediciones deben completarse y registrarse antes de considerar finalizada esta parte de la evaluación.

## 6. Evidencia de pruebas funcionales

El proyecto cuenta con pruebas automatizadas para verificar las operaciones principales del backend.

En la última ejecución registrada se obtuvieron:

- Suites por servicio en `tests/` de cada uno (ver `DESPLIEGUE.md`); ejecutar `python scripts/run_tests.py` y registrar el resultado.

Estas pruebas permiten comprobar el comportamiento funcional y los controles de acceso, pero no reemplazan una prueba de carga.

## 7. Limitaciones y mejoras pendientes

- Ejecutar pruebas de carga con concurrencia controlada.
- Registrar latencia promedio y p95.
- Medir throughput y tasa de errores.
- Registrar consumo de CPU y memoria.
- Evaluar el comportamiento de GraphQL frente a consultas complejas.
- Reconsiderar gRPC si en el futuro se implementan servicios distribuidos.

## 8. Conclusión

Analytics aplica a Fresh Bowl mediante la consulta agregada `dashboard`, que ahora combina datos de dos servicios independientes. gRPC no se adopta: el tráfico interno es de baja frecuencia y HTTP/JSON con claves por arista es suficiente. Queda pendiente ejecutar y registrar las pruebas de carga descritas en la sección 5.
