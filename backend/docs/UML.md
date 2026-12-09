# Modelos UML – Fresh Bowl (arquitectura de microservicios)

Los diagramas están en Mermaid; se visualizan directamente en GitHub, VS Code (extensión Markdown Preview Mermaid) o en <https://mermaid.live>.

Índice: 1. Componentes · 2. Despliegue · 3. Clases por servicio (con cardinalidades) · 4. Relaciones entre servicios · 5. Secuencias · 6. Estados del pedido · 7. Casos de uso.

---

## 1. Diagrama de componentes

```mermaid
flowchart LR
    NAV["Navegador<br/>Frontend HTML/JS"]
    GW["API Gateway<br/>proxy inverso + JWT + políticas"]

    subgraph RED["Red interna (sin puertos al host)"]
        AU["Auth<br/>usuarios y sesión"]
        CL["Clients<br/>fichas de clientes"]
        INV["Inventory<br/>ingredientes"]
        ORD["Orders<br/>pedidos"]
        PAY["Payments<br/>pagos"]
        GQL["GraphQL<br/>agregación"]
        V["Vault<br/>secretos"]
        D1[("auth.db")]
        D5[("clients.db")]
        D2[("inventory.db")]
        D3[("orders.db")]
        D4[("payments.db")]
    end

    NAV -- "HTTP + cookie HttpOnly" --> GW
    GW -- "HTTP + clave gateway→X" --> AU
    GW --> CL
    GW --> INV
    GW --> ORD
    GW --> PAY
    GW --> GQL

    ORD -- "HTTP: cotizar" --> INV
    ORD -- "HTTP: validar cliente" --> CL
    PAY -- "HTTP: leer / confirmar pedido" --> ORD
    GQL -- "HTTP: ingredientes" --> INV
    GQL -- "HTTP: pedidos / resumen" --> ORD

    AU --- D1
    CL --- D5
    INV --- D2
    ORD --- D3
    PAY --- D4

    V -. "token y política propios" .-> AU
    V -.-> CL
    V -.-> INV
    V -.-> ORD
    V -.-> PAY
    V -.-> GQL
    V -.-> GW
```

Reglas: cada servicio accede **solo a su base de datos**; todo lo demás se obtiene por HTTP. El Gateway es el único componente accesible desde fuera.

## 2. Diagrama de despliegue

```mermaid
flowchart TB
    subgraph HOST["Host Docker"]
        subgraph EDGE["Red edge (publica puertos)"]
            FE["nginx :8080<br/>frontend estático"]
            GWC["gateway :8000"]
        end
        subgraph INTERNAL["Red internal (internal: true)"]
            C1["auth :8001<br/>vol. auth-data"]
            C6["clients :8006<br/>vol. clients-data"]
            C2["inventory :8002<br/>vol. inventory-data"]
            C3["orders :8003<br/>vol. orders-data"]
            C4["payments :8004<br/>vol. payments-data"]
            C5["graphql :8005"]
            VA["vault :8200"]
            VI["vault-init<br/>(termina tras sembrar secretos)"]
        end
    end
    USER["Usuario"] --> FE
    USER --> GWC
    GWC --> C1 & C6 & C2 & C3 & C4 & C5
```

## 3. Diagramas de clases por servicio

### 3.1 Auth (auth.db) y Clients (clients.db)

```mermaid
classDiagram
    class User {
        +int id
        +str full_name
        +str email  «único»
        +str password_hash  «Argon2»
        +str role  «cliente|tecnico|administrador»
        +bool active
        +datetime created_at
    }
    class Client {
        +int id
        +str full_name
        +str email  «único»
        +str phone
        +bool active
        +datetime created_at
    }
    class AuthService {
        +register_user(data) User
        +authenticate_user(email, password) User
    }
    class ClientService {
        +create_client(data) Client
        +update_client(id, data) Client
        +deactivate_client(id) bool
    }
    AuthService ..> User : gestiona
    ClientService ..> Client : gestiona
```

*Justificación:* `User` (credenciales y rol) y `Client` (ficha de contacto administrada por el administrador) son entidades **independientes**: un cliente puede existir sin cuenta y una cuenta de personal no es un cliente. Por eso no hay asociación entre ambas.

### 3.2 Inventory (inventory.db)

```mermaid
classDiagram
    class Ingredient {
        +int id
        +str name  «único»
        +str category  «Bases|Proteínas|Vegetales|Complementos|Aderezos»
        +str description
        +str image_url
        +int price
        +int stock
        +bool available
        +bool active  «baja lógica»
    }
    class InventoryService {
        +get_ingredients(category, search, available) list
        +quote_items(items) lines,total | error
    }
    InventoryService ..> Ingredient
```

### 3.3 Orders (orders.db)

```mermaid
classDiagram
    class Order {
        +int id
        +int client_id  «ref. lógica a Clients, sin FK»
        +int owner_user_id  «ref. lógica a Auth; sale de la sesión, no del cuerpo»
        +str idempotency_key  «única por propietario»
        +str request_id  «correlación con la solicitud»
        +str customer_name
        +str customer_email
        +str customer_phone
        +str delivery_method  «retiro|despacho»
        +str delivery_address
        +str size  «normal|grande»
        +int base_price
        +str status
        +int total
        +datetime created_at
    }
    class OrderItem {
        +int id
        +int order_id  «FK a Order»
        +int ingredient_id  «ref. lógica a Inventory, sin FK»
        +str ingredient_name  «copia al comprar»
        +int quantity
        +int unit_price  «copia al comprar»
        +int subtotal
    }
    Order "1" *-- "1..*" OrderItem : contiene
```

*Justificación de la composición (rombo relleno):* un `OrderItem` no existe sin su `Order` (`cascade="all, delete-orphan"`). `ingredient_name` y `unit_price` se copian al comprar: si Inventory cambia el precio después, el historial del pedido no se altera. Por eso no se necesita (ni se permite) una clave foránea a otro servicio.

### 3.4 Payments (payments.db)

```mermaid
classDiagram
    class Payment {
        +int id
        +int order_id  «único; ref. lógica a Orders, sin FK»
        +int amount  «copiado del pedido»
        +str payment_method  «tarjeta|transferencia»
        +str status  «aprobado|rechazado»
        +str provider_reference
        +datetime created_at
    }
```

## 4. Relaciones entre servicios (modelo lógico global)

Las líneas punteadas son referencias **lógicas** que se validan por HTTP, no claves foráneas.

```mermaid
classDiagram
    direction LR
    class Client
    class Ingredient
    class Order
    class OrderItem
    class Payment

    Client "0..1" <.. "0..*" Order : client_id (valida Clients)
    Ingredient "1" <.. "0..*" OrderItem : ingredient_id (cotiza Inventory)
    Order "1" *-- "1..*" OrderItem
    Order "1" <.. "0..1" Payment : order_id (consulta Orders)
```

| Relación | Cardinalidad | Por qué |
|---|---|---|
| Client – Order | 0..1 a 0..* | Un pedido puede ser de invitado (sin cliente); un cliente puede tener muchos pedidos. |
| Order – OrderItem | 1 a 1..* | Un pedido debe tener al menos un ingrediente. |
| Ingredient – OrderItem | 1 a 0..* | Un ingrediente puede estar en muchos pedidos; el pedido no repite el mismo ingrediente. |
| Order – Payment | 1 a 0..1 | Un pedido se paga una sola vez (`order_id` único). |

## 5. Diagramas de secuencia

### 5.1 Crear pedido y pagar

```mermaid
sequenceDiagram
    actor U as Usuario
    participant FE as Frontend
    participant GW as Gateway
    participant OR as Orders
    participant IN as Inventory
    participant ID as Clients
    participant PA as Payments

    U->>FE: Confirmar pedido
    FE->>GW: POST /api/v1/orders/ (ingredientes y cantidades)
    GW->>GW: política: ruta pública
    GW->>OR: POST /api/v1/orders/ + clave gateway→orders
    opt viene client_id
        OR->>ID: GET /internal/v1/clients/{id} + clave orders→clients
        ID-->>OR: 200 / 404
    end
    OR->>IN: POST /internal/v1/ingredients/quote + clave orders→inventory
    IN-->>OR: precios, subtotales, total  (o 404/409)
    OR->>OR: guarda pedido (base + total)
    OR-->>GW: 201 pedido
    GW-->>FE: 201 pedido

    FE->>GW: POST /api/v1/payments/ (order_id, método)
    GW->>PA: POST /api/v1/payments/
    PA->>OR: GET /internal/v1/orders/{id} + clave payments→orders
    OR-->>PA: pedido (total, estado)
    PA->>PA: proveedor simulado
    PA->>OR: PATCH /internal/v1/orders/{id}/status = confirmado
    OR-->>PA: 200
    PA->>PA: guarda pago
    PA-->>FE: 201 pago aprobado
```

### 5.2 Inicio de sesión y acceso protegido

```mermaid
sequenceDiagram
    actor A as Administrador
    participant GW as Gateway
    participant ID as Auth
    participant OR as Orders

    A->>GW: POST /api/v1/auth/login
    GW->>ID: POST /api/v1/auth/login
    ID->>ID: verifica Argon2 y firma JWT
    ID-->>GW: 200 + Set-Cookie access_token (HttpOnly)
    GW-->>A: 200 + Set-Cookie

    A->>GW: GET /api/v1/orders/ (cookie)
    GW->>GW: valida firma/expiración; rol ∈ {administrador, tecnico}
    GW->>OR: GET + X-User-Id/X-User-Role + clave (sin cookie)
    OR->>OR: confirma rol en cabecera confiable
    OR-->>A: 200 lista de pedidos
```

### 5.3 Dashboard GraphQL agregado

```mermaid
sequenceDiagram
    participant GW as Gateway
    participant GQ as GraphQL
    participant IN as Inventory
    participant OR as Orders

    GW->>GQ: POST /api/v1/graphql {dashboard}
    GQ->>GQ: permiso por campo + límites de profundidad/alias
    par en paralelo
        GQ->>IN: GET /api/v1/ingredients/?available=true
        GQ->>OR: GET /internal/v1/orders/summary
    end
    IN-->>GQ: ingredientes
    OR-->>GQ: total_orders, total_sales
    GQ-->>GW: {availableIngredients, totalOrders, totalSales}
```

## 6. Estados del pedido

```mermaid
stateDiagram-v2
    [*] --> pendiente : POST /orders
    pendiente --> confirmado : pago aprobado (Payments)
    pendiente --> cancelado : personal
    confirmado --> en_preparacion
    en_preparacion --> listo
    listo --> en_camino : despacho
    listo --> entregado : retiro
    en_camino --> entregado
    confirmado --> cancelado : personal
    entregado --> [*]
    cancelado --> [*]
```

*Nota:* el código valida que el estado pertenezca al conjunto permitido, pero **no impone el orden** de las transiciones; el diagrama describe el flujo de negocio previsto.

## 7. Casos de uso

```mermaid
flowchart LR
    G(["Invitado / Cliente"])
    T(["Técnico"])
    A(["Administrador"])

    G --> U1["Ver catálogo"]
    G --> U2["Crear pedido"]
    G --> U3["Pagar pedido"]
    G --> U4["Registrarse / iniciar sesión"]
    T --> U5["Consultar y actualizar pedidos"]
    T --> U6["Consultar pagos"]
    T --> U7["Consultas GraphQL"]
    A --> U5
    A --> U6
    A --> U7
    A --> U8["Administrar ingredientes"]
    A --> U9["Administrar clientes"]
```


### 5.4 Pedido propio, denegación de pedido ajeno e idempotencia (Unidad 3)

```mermaid
sequenceDiagram
    actor C as Cliente (sesión)
    participant FE as Frontend
    participant GW as Gateway
    participant OR as Orders

    FE->>GW: POST /orders/ + Idempotency-Key K + X-Request-Id R (cookie)
    GW->>GW: valida JWT → X-User-Id=7, rol cliente
    GW->>OR: POST + X-User-Id=7 + K + R (sin cookie)
    OR->>OR: propietario = 7 (de la identidad, nunca del cuerpo)
    OR->>OR: ¿existe (7, K)? no → crea pedido (request_id=R)
    OR-->>FE: 201 pedido #10

    Note over FE,OR: corte de red: el navegador reintenta con la MISMA clave K
    FE->>GW: POST /orders/ + K
    GW->>OR: POST + X-User-Id=7 + K
    OR->>OR: existe (7, K) y mismo contenido → no cotiza ni descuenta
    OR-->>FE: 200 pedido #10 + Idempotent-Replay: true

    FE->>GW: GET /orders/11 (pedido de otra persona)
    GW->>OR: GET + X-User-Id=7
    OR->>OR: owner_user_id(11)=8 ≠ 7 y rol cliente
    OR-->>FE: 403 «No tiene permiso para ver un pedido que no es suyo»
```

### 5.5 Correlación de una solicitud

```mermaid
sequenceDiagram
    participant FE as Navegador
    participant GW as Gateway
    participant OR as Orders
    participant IN as Inventory
    participant DB as orders.db

    FE->>GW: X-Request-Id: ui-7f3a…
    GW->>GW: valida formato (8–64, [A-Za-z0-9._-]) o genera uno
    GW->>OR: mismo X-Request-Id
    OR->>IN: mismo X-Request-Id (hook httpx)
    OR->>DB: orders.request_id = ui-7f3a…
    OR-->>GW: 201
    GW-->>FE: 201 + X-Request-Id (pie de la pantalla y «código de seguimiento»)
    Note over GW,IN: cada servicio escribe request_id=… en su log de acceso
```
