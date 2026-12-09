
#!/bin/sh
# Recupera los secretos y tokens después de reiniciar Vault.
# No elimina ni modifica las bases de datos.

set -eu

cd "$(dirname "$0")/.."

echo "Esperando a que Vault esté disponible..."

until docker compose exec -T vault vault status \
  -address=http://127.0.0.1:8200 >/dev/null 2>&1
do
  sleep 2
done

echo "Vault está disponible."
echo "Regenerando secretos, políticas y tokens..."

docker compose run --rm vault-init

echo "Inicialización correcta."
echo "Reiniciando los servicios..."

docker compose restart auth clients inventory orders payments graphql gateway

echo "Recuperación de Vault completada."
