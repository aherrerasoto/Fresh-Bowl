#!/bin/sh
# Inicializa Vault (modo desarrollo) con:
#   - una política y un token POR SERVICIO (cada uno solo lee su ruta)
#   - secretos generados aleatoriamente: nada queda escrito en el repositorio
#   - una clave distinta por cada par llamador -> destino
# En producción se usaría un Vault persistente con AppRole; aquí se demuestra
# el modelo de aislamiento de secretos.
set -eu

export VAULT_ADDR="${VAULT_ADDR:-http://vault:8200}"
export VAULT_TOKEN="${VAULT_ROOT_TOKEN:?falta VAULT_ROOT_TOKEN}"

rand() { head -c 32 /dev/urandom | od -An -tx1 | tr -d ' \n'; }

JWT_SECRET="$(rand)"

# Claves por arista (llamador -> destino)
GW_AUTH="$(rand)"; GW_CLIENTS="$(rand)"; GW_INVENTORY="$(rand)"; GW_ORDERS="$(rand)"
GW_PAYMENTS="$(rand)"; GW_GRAPHQL="$(rand)"
ORD_INVENTORY="$(rand)"; ORD_CLIENTS="$(rand)"
PAY_ORDERS="$(rand)"
GQL_INVENTORY="$(rand)"; GQL_ORDERS="$(rand)"

vault secrets list -format=json | grep -q '"secret/"' || vault secrets enable -path=secret kv-v2

put() { # servicio, resto de pares clave=valor
  svc="$1"; shift
  vault kv put -mount=secret "freshbowl/$svc" "$@" >/dev/null
  printf 'path "secret/data/freshbowl/%s" { capabilities = ["read"] }\n' "$svc" \
    | vault policy write "fb-$svc" - >/dev/null
  vault token create -orphan -no-default-policy -policy="fb-$svc" -field=token \
    > "/tokens/$svc/token"
  chmod 444 "/tokens/$svc/token"
}

put auth \
  DATABASE_URL="sqlite:////app/data/auth.db" \
  JWT_SECRET_KEY="$JWT_SECRET" \
  CALLER_KEYS="{\"gateway\":\"$GW_AUTH\"}"

put clients \
  DATABASE_URL="sqlite:////app/data/clients.db" \
  CALLER_KEYS="{\"gateway\":\"$GW_CLIENTS\",\"orders\":\"$ORD_CLIENTS\"}"

put inventory \
  DATABASE_URL="sqlite:////app/data/inventory.db" \
  CALLER_KEYS="{\"gateway\":\"$GW_INVENTORY\",\"orders\":\"$ORD_INVENTORY\",\"graphql\":\"$GQL_INVENTORY\"}"

put orders \
  DATABASE_URL="sqlite:////app/data/orders.db" \
  CALLER_KEYS="{\"gateway\":\"$GW_ORDERS\",\"payments\":\"$PAY_ORDERS\",\"graphql\":\"$GQL_ORDERS\"}" \
  OUTBOUND_KEYS="{\"inventory\":\"$ORD_INVENTORY\",\"clients\":\"$ORD_CLIENTS\"}"

put payments \
  DATABASE_URL="sqlite:////app/data/payments.db" \
  CALLER_KEYS="{\"gateway\":\"$GW_PAYMENTS\"}" \
  OUTBOUND_KEYS="{\"orders\":\"$PAY_ORDERS\"}"

put graphql \
  CALLER_KEYS="{\"gateway\":\"$GW_GRAPHQL\"}" \
  OUTBOUND_KEYS="{\"inventory\":\"$GQL_INVENTORY\",\"orders\":\"$GQL_ORDERS\"}"

# El Gateway NO recibe credenciales de bases de datos
put gateway \
  JWT_SECRET_KEY="$JWT_SECRET" \
  OUTBOUND_KEYS="{\"auth\":\"$GW_AUTH\",\"clients\":\"$GW_CLIENTS\",\"inventory\":\"$GW_INVENTORY\",\"orders\":\"$GW_ORDERS\",\"payments\":\"$GW_PAYMENTS\",\"graphql\":\"$GW_GRAPHQL\"}"

echo "Vault inicializado: 7 políticas, 7 tokens, secretos diferenciados."
