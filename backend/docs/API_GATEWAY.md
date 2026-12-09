# API Gateway, políticas y fronteras de confianza

## 1. Qué es ahora el Gateway

Un **proceso independiente** (`gateway/gateway_service`) que actúa como proxy inverso. Antes era un middleware dentro de la misma aplicación y no reenviaba nada a otro componente: las políticas se evaluaban y la solicitud seguía al router local. Ahora la solicitud **sale** del Gateway por HTTP hacia el servicio dueño del recurso.

## 2. Flujo de una solicitud

1. Normaliza la ruta y rechaza `..` o `//` (400).
2. Resuelve el servicio destino por prefijo; si no existe → **404**.
3. Busca la política (ruta + método); si no existe → **403** (*denegar por defecto*).
4. Si la ruta es protegida: valida el JWT de la cookie (firma, expiración, rol). Sin sesión → **401**; rol no autorizado → **403**. La solicitud **no se reenvía**.
5. Construye una solicitud nueva: copia solo `Content-Type`, `Accept`, `Accept-Language` y `User-Agent`; **descarta `Cookie`** y cualquier `X-User-*`/`X-Service-*` enviado por el cliente; agrega la identidad validada y la clave del servicio destino.
6. Reenvía (con el mismo `X-Request-Id`, ver correlación) y devuelve la respuesta (incluidos `Set-Cookie` del login). Servicio caído → **502**; demasiado lento → **504**.

## 3. Rutas y políticas

| Prefijo externo | Servicio | Política |
|---|---|---|
| `/api/v1/ingredients` | inventory | GET público; POST/PATCH/DELETE administrador |
| `/api/v1/clients` | clients | administrador |
| `/api/v1/orders` | orders | POST público (identifica al propietario si hay sesión); `GET /`, `PATCH` administrador y técnico; `GET /mine` y `GET /{id}` cualquier rol autenticado (Orders aplica la propiedad: 403 si el pedido es ajeno) |
| `/api/v1/payments` | payments | POST público; GET administrador y técnico |
| `/api/v1/auth` | auth | POST público; `GET /me` cualquier rol autenticado |
| `/api/v1/graphql` | graphql | GET/POST administrador y técnico |
| `/api/v1/gateway/status` | gateway | público |
| `/api/v1/gateway/policies` | gateway | administrador (antes era público) |

Las rutas `/internal/...` **no tienen prefijo en el Gateway**: no son alcanzables desde fuera.

## 4. Fronteras de confianza

```mermaid
flowchart LR
    N["Navegador<br/>NO confiable"] -->|"cookie JWT"| G["Gateway<br/>valida identidad"]
    G -->|"clave gateway→X<br/>X-User-*"| S["Servicios<br/>confían solo en el Gateway"]
    S -->|"clave de arista"| S2["Otros servicios"]
    S --> DB[("BD propia")]
```

| Frontera | Control |
|---|---|
| Navegador → Gateway | Único punto de entrada; CORS con orígenes explícitos; cookie HttpOnly. Precios y totales nunca se aceptan del navegador. |
| Gateway → servicio | Clave exclusiva por servicio. El servicio solo acepta `X-User-*` si el llamador autenticado es el Gateway. |
| Servicio → servicio | Clave por arista + restricción por ruta (`require_callers`). |
| Servicio → BD | Cada servicio solo accede a la suya. |
| Servicio → Vault | Token y política propios (solo lectura de su ruta). |

## 5. Defensa en profundidad

Los servicios **no confían ciegamente** en el Gateway: rechazan sin credenciales de servicio (401), exigen el rol también en sus propios endpoints y limitan las rutas internas por llamador (403). Esto está cubierto por pruebas en cada servicio.

## 6. Limitaciones

- El Gateway acepta el JWT hasta su expiración (30 min); no consulta si el usuario fue desactivado.
- HTTP sin TLS dentro de la red interna; HTTPS y `COOKIE_SECURE=true` son necesarios en producción.
- Sin limitación de tasa ni protección CSRF más allá de `SameSite=Lax`.
- Gateway único (punto único de fallo); en producción se replicaría.
