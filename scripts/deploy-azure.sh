#!/usr/bin/env bash
set -euo pipefail

: "${AZURE_RESOURCE_GROUP:?Set AZURE_RESOURCE_GROUP}"
: "${AZURE_LOCATION:?Set AZURE_LOCATION}"
: "${AZURE_CONTAINER_APP_NAME:?Set AZURE_CONTAINER_APP_NAME}"
: "${AZURE_OPENAI_ENDPOINT:?Set AZURE_OPENAI_ENDPOINT}"
: "${AZURE_OPENAI_DEPLOYMENT_NAME:?Set AZURE_OPENAI_DEPLOYMENT_NAME}"
: "${AZURE_OPENAI_API_KEY:?Set the AZURE_OPENAI_API_KEY secret}"
: "${SERPAPI_KEY:?Set the SERPAPI_KEY secret}"

AZURE_OPENAI_API_VERSION="${AZURE_OPENAI_API_VERSION:-2024-12-01-preview}"

az extension add --name containerapp --upgrade --yes

az containerapp up \
  --name "$AZURE_CONTAINER_APP_NAME" \
  --resource-group "$AZURE_RESOURCE_GROUP" \
  --location "$AZURE_LOCATION" \
  --source . \
  --ingress external \
  --target-port 8501

secrets=(
  "azure-openai-api-key=$AZURE_OPENAI_API_KEY"
  "serpapi-key=$SERPAPI_KEY"
)
env_vars=(
  "AZURE_OPENAI_ENDPOINT=$AZURE_OPENAI_ENDPOINT"
  "AZURE_OPENAI_DEPLOYMENT_NAME=$AZURE_OPENAI_DEPLOYMENT_NAME"
  "AZURE_OPENAI_API_VERSION=$AZURE_OPENAI_API_VERSION"
  "AZURE_OPENAI_API_KEY=secretref:azure-openai-api-key"
  "SERPAPI_KEY=secretref:serpapi-key"
  "ENABLE_SENSITIVE_DATA=false"
  "TELEMETRY_DB_PATH=/tmp/agent_observability.sqlite3"
)

if [[ -n "${ADMIN_USERNAME:-}" || -n "${ADMIN_PASSWORD_SALT:-}" || -n "${ADMIN_PASSWORD_HASH:-}" ]]; then
  : "${ADMIN_USERNAME:?Set all three admin credential secrets}"
  : "${ADMIN_PASSWORD_SALT:?Set all three admin credential secrets}"
  : "${ADMIN_PASSWORD_HASH:?Set all three admin credential secrets}"
  secrets+=(
    "admin-username=$ADMIN_USERNAME"
    "admin-password-salt=$ADMIN_PASSWORD_SALT"
    "admin-password-hash=$ADMIN_PASSWORD_HASH"
  )
  env_vars+=(
    "ADMIN_USERNAME=secretref:admin-username"
    "ADMIN_PASSWORD_SALT=secretref:admin-password-salt"
    "ADMIN_PASSWORD_HASH=secretref:admin-password-hash"
  )
fi

az containerapp secret set \
  --name "$AZURE_CONTAINER_APP_NAME" \
  --resource-group "$AZURE_RESOURCE_GROUP" \
  --secrets "${secrets[@]}"

az containerapp update \
  --name "$AZURE_CONTAINER_APP_NAME" \
  --resource-group "$AZURE_RESOURCE_GROUP" \
  --set-env-vars "${env_vars[@]}" \
  --min-replicas 0 \
  --max-replicas 2

fqdn="$(az containerapp show \
  --name "$AZURE_CONTAINER_APP_NAME" \
  --resource-group "$AZURE_RESOURCE_GROUP" \
  --query properties.configuration.ingress.fqdn \
  --output tsv)"

printf 'Travel Assistant is available at https://%s\n' "$fqdn"
