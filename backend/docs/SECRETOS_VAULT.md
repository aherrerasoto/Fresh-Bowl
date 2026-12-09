# Gestión de secretos con HashiCorp Vault

## 1. Principios

1. **Sin valores predeterminados.** No existe ninguna clave de respaldo en el código. Antes, `vault.py` devolvía `"clave-temporal-solo-para-desarrollo"` si Vault fallaba; ahora un secreto ausente impide que el servicio arranque (`SecretsError`).
2. **Falla cerrada.** Si `VAULT_ADDR` está configurado y Vault no responde, el servicio no arranca; no cae silenciosamente a variables de entorno.
3. **Secretos diferenciados por servicio.** Cada servicio tiene su propia ruta (`secret/freshbowl/<servicio>`), su propia **política** (solo `read` sobre esa ruta) y su propio **token**. Comprometer un servicio no revela los secretos de otro.
4. **Una clave por cada par llamador → destino.** Si `orders` es comprometido, no puede hacerse pasar por `gateway` ante `inventory`.
5. **Nada en el repositorio.** `vault/init.sh` genera todos los secretos al azar al iniciar el entorno. Lo único que se configura a mano es `VAULT_ROOT_TOKEN` en `.env` (no versionado).
6. **Modo desarrollo explícito.** Las variables de entorno solo se aceptan con `ALLOW_ENV_SECRETS=true` y con nombre `<SERVICIO>_<SECRETO>` (p. ej. `ORDERS_DATABASE_URL`). Lo usan las pruebas automatizadas y `scripts/dev_run.py`.

## 2. Matriz de secretos por servicio

| Secreto | gateway | auth | clients | inventory | orders | payments | graphql |
|---|:-:|:-:|:-:|:-:|:-:|:-:|:-:|
| `JWT_SECRET_KEY` (firma/verifica sesión) | verifica | **firma** | — | — | — | — | — |
| `DATABASE_URL` | — | propia | propia | propia | propia | propia | — |
| `CALLER_KEYS` (quién puede llamarme) | — | gateway | gateway, orders | gateway, orders, graphql | gateway, payments, graphql | gateway | gateway |
| `OUTBOUND_KEYS` (a quién llamo) | los 6 servicios | — | — | — | inventory, clients | orders | inventory, orders |

Observaciones:
- El **Gateway no conoce ninguna URL de base de datos**, e inventory/orders/payments/graphql **no conocen la clave JWT**.
- Solo `auth` y `gateway` comparten `JWT_SECRET_KEY` (HS256). Una mejora posible es firmar con clave asimétrica (RS256/ES256) para que el Gateway solo tenga la clave pública.

## 3. Identidades de servicio (aristas)

| Llamador → Destino | Para qué |
|---|---|
| gateway → auth, clients, inventory, orders, payments, graphql | Reenviar solicitudes de usuarios |
| orders → inventory | Cotizar ingredientes |
| orders → clients | Validar `client_id` |
| payments → orders | Leer y confirmar pedidos |
| graphql → inventory, orders | Agregar datos |

Cada servicio rechaza (401) cualquier solicitud sin `X-Service-Name`/`X-Service-Key` válidos, y las rutas `/internal/...` además limitan **qué servicio** puede llamarlas (403).

## 4. Rotación y revocación

- **Rotación:** actualizar el secreto con `vault kv put secret/freshbowl/<servicio> ...` y reiniciar el servicio. Para una clave de arista hay que actualizar el par (llamador y destino).
- **Revocación:** `vault token revoke` sobre el token del servicio comprometido; deja de poder leer sus secretos.
- **No automatizado:** la rotación automática no está implementada (mejora pendiente: Vault Agent / secretos dinámicos).

## 5. Limitaciones conocidas

- Vault corre en **modo desarrollo** (en memoria, sin TLS): cada reinicio regenera secretos y tokens. En producción: Vault persistente, TLS y AppRole en lugar de tokens de larga vida.
- El token raíz solo lo usa el contenedor `vault-init` (efímero); nunca llega a los servicios.
- La comunicación interna es HTTP sin TLS dentro de una red Docker aislada (`internal: true`). En producción se usaría mTLS.
