#!/usr/bin/env bash
# ============================================================================
# Gift Order App - Azure Deployment Script
# ============================================================================
# One-click deployment to Azure App Service with Docker container.
# 
# Requirements:
#   - Azure CLI (az) installed and authenticated
#   - Docker installed with buildx support
#   - deploy.conf configured with your Azure details
#
# Usage:
#   ./deploy.sh                    # Deploy using settings in deploy.conf
#   ./deploy.sh --verify-only      # Verify settings without deploying
#   ./deploy.sh --help             # Show help
# ============================================================================

set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "${ROOT_DIR}"

# ============================================================================
# Logging and Utilities
# ============================================================================

COLORS_ENABLED=true
if [[ ! -t 1 ]]; then
  COLORS_ENABLED=false
fi

log() {
  printf '[%s] %s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$*"
}

success() {
  if [[ "${COLORS_ENABLED}" == "true" ]]; then
    printf '\033[0;32m✓ %s\033[0m\n' "$*"
  else
    printf '✓ %s\n' "$*"
  fi
}

error() {
  if [[ "${COLORS_ENABLED}" == "true" ]]; then
    printf '\033[0;31m✗ %s\033[0m\n' "$*" >&2
  else
    printf '✗ %s\n' "$*" >&2
  fi
}

warning() {
  if [[ "${COLORS_ENABLED}" == "true" ]]; then
    printf '\033[0;33m⚠ %s\033[0m\n' "$*"
  else
    printf '⚠ %s\n' "$*"
  fi
}

info() {
  if [[ "${COLORS_ENABLED}" == "true" ]]; then
    printf '\033[0;36mℹ %s\033[0m\n' "$*"
  else
    printf 'ℹ %s\n' "$*"
  fi
}

require_command() {
  if ! command -v "$1" >/dev/null 2>&1; then
    error "Missing required command: $1"
    exit 1
  fi
}

require_value() {
  local var_name="$1"
  local var_value="$2"
  
  if [[ -z "${var_value}" || "${var_value}" == "CHANGE_ME" ]]; then
    error "Configuration error: ${var_name} is not set or is still a placeholder"
    exit 1
  fi
}

load_env_file() {
  local env_file="$1"
  local line key value

  [[ -f "${env_file}" ]] || return 0

  while IFS= read -r line || [[ -n "${line}" ]]; do
    line="${line%$'\r'}"
    [[ -z "${line}" ]] && continue
    [[ "${line}" == \#* ]] && continue
    [[ "${line}" != *=* ]] && continue

    key="${line%%=*}"
    value="${line#*=}"

    key="${key#"${key%%[![:space:]]*}"}"
    key="${key%"${key##*[![:space:]]}"}"
    [[ -z "${key}" ]] && continue

    export "${key}=${value}"
  done < "${env_file}"
}

# ============================================================================
# Azure CLI Helper
# ============================================================================

az_cli() {
  AZURE_CONFIG_DIR="${AZURE_CONFIG_DIR}" az "$@" --only-show-errors 2>&1
}

# ============================================================================
# Help
# ============================================================================

show_help() {
  cat <<'EOF'
Gift Order App - Azure Deployment Script

USAGE:
  ./deploy.sh                    Deploy using deploy.conf settings
  ./deploy.sh --verify-only      Verify configuration without deploying
  ./deploy.sh --help             Show this help message

SETUP:
  1. Copy deploy.conf.example to deploy.conf
  2. Edit deploy.conf with your Azure details:
     - AZURE_SUBSCRIPTION_ID
     - AZURE_RESOURCE_GROUP
     - AZURE_REGISTRY_NAME
     - AZURE_WEBAPP_NAME
     - AZURE_REGISTRY_REPOSITORY
  3. Run: ./deploy.sh

WHAT IT DOES:
  1. Validates configuration and prerequisites
  2. Authenticates with Azure CLI
  3. Builds Docker image locally
  4. Pushes to Azure Container Registry
  5. Updates App Service with new image
  6. Restarts the web app
  7. Waits for startup and tests health endpoint

REQUIREMENTS:
  - Azure CLI (az command)
  - Docker with buildx support
  - Authenticated Azure account

TROUBLESHOOTING:
  - Check deploy.conf for correct values
  - Ensure Azure CLI is logged in: az account show
  - Check Docker is running: docker ps
  - View logs: az webapp log tail --name WEBAPP --resource-group RG

EOF
}

# ============================================================================
# Configuration Loading
# ============================================================================

load_configuration() {
  local conf_file="${ROOT_DIR}/deploy.conf"
  
  if [[ ! -f "${conf_file}" ]]; then
    error "Configuration file not found: ${conf_file}"
    echo ""
    echo "Create it by copying deploy.conf.example:"
    echo "  cp deploy.conf.example deploy.conf"
    echo ""
    echo "Then edit deploy.conf with your Azure details."
    exit 1
  fi
  
  # Source the config file
  # shellcheck disable=SC1090
  source "${conf_file}"
  
  # Validate required variables
  require_value "AZURE_SUBSCRIPTION_ID" "${AZURE_SUBSCRIPTION_ID:-}"
  require_value "AZURE_RESOURCE_GROUP" "${AZURE_RESOURCE_GROUP:-}"
  require_value "AZURE_REGISTRY_NAME" "${AZURE_REGISTRY_NAME:-}"
  require_value "AZURE_WEBAPP_NAME" "${AZURE_WEBAPP_NAME:-}"
  require_value "AZURE_REGISTRY_REPOSITORY" "${AZURE_REGISTRY_REPOSITORY:-}"
  
  # Set defaults for optional values
  AZURE_IMAGE_TAG="${AZURE_IMAGE_TAG:-v1}"
  AZURE_BUILD_PLATFORM="${AZURE_BUILD_PLATFORM:-linux/amd64}"
  AZURE_DOCKER_CONTEXT="${AZURE_DOCKER_CONTEXT:-.}"
  AZURE_CONFIG_DIR="${AZURE_CONFIG_DIR:-${HOME}/.azure}"
  AZURE_WAIT_TIMEOUT="${AZURE_WAIT_TIMEOUT:-300}"
  
  # Derived values
  LOCAL_IMAGE="${AZURE_REGISTRY_REPOSITORY}:${AZURE_IMAGE_TAG}"
}

# ============================================================================
# Verification
# ============================================================================

verify_prerequisites() {
  info "Checking prerequisites..."
  
  require_command az
  success "Azure CLI found"
  
  require_command docker
  success "Docker found"
  
  # Check docker buildx
  if ! docker buildx version >/dev/null 2>&1; then
    error "Docker buildx not available. Install: docker buildx create --use"
    exit 1
  fi
  success "Docker buildx available"
  
  # Check Azure CLI auth
  if ! az_cli account show >/dev/null 2>&1; then
    info "Azure CLI not authenticated. Starting login..."
    az_cli login --use-device-code >/dev/null || {
      error "Azure CLI login failed"
      exit 1
    }
    success "Azure CLI authenticated"
  else
    success "Azure CLI authenticated"
  fi
}

verify_azure_resources() {
  info "Verifying Azure resources..."
  
  # Check subscription
  if ! az_cli account set --subscription "${AZURE_SUBSCRIPTION_ID}" >/dev/null 2>&1; then
    error "Cannot access subscription: ${AZURE_SUBSCRIPTION_ID}"
    echo "  Check AZURE_SUBSCRIPTION_ID in deploy.conf"
    exit 1
  fi
  success "Subscription: ${AZURE_SUBSCRIPTION_ID}"
  
  # Check resource group
  if ! az_cli group show --name "${AZURE_RESOURCE_GROUP}" >/dev/null 2>&1; then
    error "Resource group not found: ${AZURE_RESOURCE_GROUP}"
    echo "  Check AZURE_RESOURCE_GROUP in deploy.conf"
    exit 1
  fi
  success "Resource group: ${AZURE_RESOURCE_GROUP}"
  
  # Check container registry
  if ! az_cli acr show --name "${AZURE_REGISTRY_NAME}" --resource-group "${AZURE_RESOURCE_GROUP}" >/dev/null 2>&1; then
    error "Container registry not found: ${AZURE_REGISTRY_NAME}"
    echo "  Check AZURE_REGISTRY_NAME in deploy.conf"
    exit 1
  fi
  success "Container registry: ${AZURE_REGISTRY_NAME}"
  
  # Check web app
  if ! az_cli webapp show --name "${AZURE_WEBAPP_NAME}" --resource-group "${AZURE_RESOURCE_GROUP}" >/dev/null 2>&1; then
    error "Web app not found: ${AZURE_WEBAPP_NAME}"
    echo "  Check AZURE_WEBAPP_NAME in deploy.conf"
    exit 1
  fi
  success "Web app: ${AZURE_WEBAPP_NAME}"
  
  # Get ACR login server
  AZURE_LOGIN_SERVER="$(az_cli acr show --name "${AZURE_REGISTRY_NAME}" --resource-group "${AZURE_RESOURCE_GROUP}" --query loginServer -o tsv)"
  REMOTE_IMAGE="${AZURE_LOGIN_SERVER}/${AZURE_REGISTRY_REPOSITORY}:${AZURE_IMAGE_TAG}"
  success "ACR login server: ${AZURE_LOGIN_SERVER}"
}

verify_configuration() {
  info "Configuration Summary:"
  echo "  Subscription      : ${AZURE_SUBSCRIPTION_ID}"
  echo "  Resource Group    : ${AZURE_RESOURCE_GROUP}"
  echo "  Container Registry: ${AZURE_REGISTRY_NAME} (${AZURE_LOGIN_SERVER})"
  echo "  Web App           : ${AZURE_WEBAPP_NAME}"
  echo "  Image Repository  : ${AZURE_REGISTRY_REPOSITORY}"
  echo "  Image Tag         : ${AZURE_IMAGE_TAG}"
  echo "  Build Platform    : ${AZURE_BUILD_PLATFORM}"
  echo "  Docker Context    : ${AZURE_DOCKER_CONTEXT}"
  echo ""
  echo "  Local Image       : ${LOCAL_IMAGE}"
  echo "  Remote Image      : ${REMOTE_IMAGE}"
}

# ============================================================================
# Deployment
# ============================================================================

build_docker_image() {
  info "Building Docker image: ${LOCAL_IMAGE}"
  info "Platform: ${AZURE_BUILD_PLATFORM}"
  
  if ! docker buildx build \
    --no-cache \
    --platform "${AZURE_BUILD_PLATFORM}" \
    -t "${LOCAL_IMAGE}" \
    --load \
    "${AZURE_DOCKER_CONTEXT}"; then
    error "Docker build failed"
    exit 1
  fi
  
  success "Docker image built: ${LOCAL_IMAGE}"
}

push_to_registry() {
  info "Logging into Azure Container Registry"
  if ! az_cli acr login --name "${AZURE_REGISTRY_NAME}" >/dev/null 2>&1; then
    error "ACR login failed"
    exit 1
  fi
  success "Logged into ACR"
  
  info "Tagging image as ${REMOTE_IMAGE}"
  docker tag "${LOCAL_IMAGE}" "${REMOTE_IMAGE}"
  success "Image tagged"
  
  info "Pushing image to registry (this may take a few minutes)..."
  if ! docker push "${REMOTE_IMAGE}"; then
    error "Docker push failed"
    exit 1
  fi
  success "Image pushed to registry"
}

update_web_app() {
  info "Updating web app with new image"
  
  if ! az_cli webapp config container set \
    --name "${AZURE_WEBAPP_NAME}" \
    --resource-group "${AZURE_RESOURCE_GROUP}" \
    --container-image-name "${REMOTE_IMAGE}" \
    --output none; then
    error "Failed to update web app image"
    exit 1
  fi
  success "Web app image updated"
  
  info "Restarting web app..."
  if ! az_cli webapp restart \
    --name "${AZURE_WEBAPP_NAME}" \
    --resource-group "${AZURE_RESOURCE_GROUP}" \
    --output none; then
    error "Failed to restart web app"
    exit 1
  fi
  success "Web app restarted"
}

wait_for_startup() {
  info "Waiting for web app to start (up to ${AZURE_WAIT_TIMEOUT}s)..."
  
  local default_hostname
  default_hostname="$(az_cli webapp show \
    --name "${AZURE_WEBAPP_NAME}" \
    --resource-group "${AZURE_RESOURCE_GROUP}" \
    --query defaultHostName -o tsv)"
  
  local health_url="https://${default_hostname}/healthz"
  local elapsed=0
  local interval=5
  
  while [[ $elapsed -lt ${AZURE_WAIT_TIMEOUT} ]]; do
    if curl -fsS "${health_url}" >/dev/null 2>&1; then
      success "Web app is healthy"
      echo ""
      echo "Deployment Summary:"
      echo "  Web App URL: https://${default_hostname}"
      echo "  Public Form: https://${default_hostname}/"
      echo "  Admin Login: https://${default_hostname}/admin/login"
      echo ""
      return 0
    fi
    
    echo "  Still starting... ($elapsed/${AZURE_WAIT_TIMEOUT}s)"
    sleep "${interval}"
    elapsed=$((elapsed + interval))
  done
  
  warning "Web app did not respond within ${AZURE_WAIT_TIMEOUT}s"
  echo ""
  echo "This may be normal. Check the logs:"
  echo "  az webapp log tail --name ${AZURE_WEBAPP_NAME} --resource-group ${AZURE_RESOURCE_GROUP}"
}

# ============================================================================
# Main
# ============================================================================

main() {
  local mode="${1:-deploy}"
  
  case "${mode}" in
    --help)
      show_help
      exit 0
      ;;
    --verify-only)
      load_configuration
      verify_prerequisites
      verify_azure_resources
      verify_configuration
      success "Configuration verified successfully"
      exit 0
      ;;
    deploy)
      echo "Gift Order App - Azure Deployment"
      echo "=================================="
      echo ""
      
      load_configuration
      verify_prerequisites
      verify_azure_resources
      verify_configuration
      
      echo ""
      read -p "Continue with deployment? (yes/no): " -r confirmation
      if [[ ! "${confirmation}" =~ ^[Yy]([Ee][Ss])?$ ]]; then
        info "Deployment cancelled"
        exit 0
      fi
      
      echo ""
      build_docker_image
      echo ""
      push_to_registry
      echo ""
      update_web_app
      echo ""
      wait_for_startup
      
      success "Deployment complete!"
      exit 0
      ;;
    *)
      error "Unknown option: ${mode}"
      show_help
      exit 1
      ;;
  esac
}

main "$@"
