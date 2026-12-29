#!/usr/bin/env bash
# ============================================================================
# Gift Order App - Post-Deployment Verification Script
# ============================================================================
# Verify that the deployed app is working correctly after deployment.
#
# Usage:
#   ./verify-deployment.sh https://your-app-name.azurewebsites.net
#   ./verify-deployment.sh  # Uses default from deploy.conf
#
# ============================================================================

set -euo pipefail

COLORS_ENABLED=true
if [[ ! -t 1 ]]; then
  COLORS_ENABLED=false
fi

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

# ============================================================================
# Main Verification
# ============================================================================

main() {
  local app_url="${1:-}"
  
  # If no URL provided, try to get it from deploy.conf
  if [[ -z "${app_url}" ]]; then
    local conf_file="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)/deploy.conf"
    
    if [[ ! -f "${conf_file}" ]]; then
      error "No URL provided and deploy.conf not found"
      echo ""
      echo "Usage:"
      echo "  $0 https://your-app-name.azurewebsites.net"
      exit 1
    fi
    
    # Source config to get webapp name
    source "${conf_file}"
    
    if [[ -z "${AZURE_WEBAPP_NAME:-}" ]]; then
      error "AZURE_WEBAPP_NAME not set in deploy.conf"
      exit 1
    fi
    
    app_url="https://${AZURE_WEBAPP_NAME}.azurewebsites.net"
  fi
  
  # Normalize URL (remove trailing slash)
  app_url="${app_url%/}"
  
  echo "Gift Order App - Post-Deployment Verification"
  echo "=============================================="
  echo ""
  echo "Testing: ${app_url}"
  echo ""
  
  local failed=0
  local warnings_count=0
  
  # Test 1: Health endpoint
  info "Test 1: Health endpoint"
  if curl -fsS "${app_url}/healthz" >/dev/null 2>&1; then
    success "Health check passed"
  else
    error "Health check failed"
    failed=$((failed + 1))
  fi
  echo ""
  
  # Test 2: Public form loads
  info "Test 2: Public form (GET /orders)"
  if curl -fsS "${app_url}/orders" | grep -q "Gift Order\|gift" 2>/dev/null; then
    success "Public form loads"
  else
    error "Public form not accessible or missing content"
    failed=$((failed + 1))
  fi
  echo ""
  
  # Test 3: Landing page loads
  info "Test 3: Landing page (GET /)"
  if curl -fsS "${app_url}/" | grep -q "html\|Gift" 2>/dev/null; then
    success "Landing page loads"
  else
    error "Landing page not accessible"
    failed=$((failed + 1))
  fi
  echo ""
  
  # Test 4: Admin login page loads
  info "Test 4: Admin login page (GET /admin/login)"
  if curl -fsS "${app_url}/admin/login" | grep -q "password\|login\|admin" 2>/dev/null; then
    success "Admin login page loads"
  else
    error "Admin login page not accessible"
    failed=$((failed + 1))
  fi
  echo ""
  
  # Test 5: Static files served
  info "Test 5: Static files (CSS, images)"
  if curl -fsS -o /dev/null -w "%{http_code}" "${app_url}/static/styles.css" | grep -q "200"; then
    success "Static CSS loads"
  else
    warning "Static CSS may not be accessible"
    warnings_count=$((warnings_count + 1))
  fi
  echo ""
  
  # Test 6: Security headers
  info "Test 6: Security headers"
  local headers
  headers=$(curl -fsS -I "${app_url}/" 2>/dev/null || echo "")
  
  local security_ok=0
  if echo "${headers}" | grep -qi "Content-Security-Policy"; then
    success "CSP header present"
    security_ok=$((security_ok + 1))
  else
    warning "CSP header missing"
    warnings_count=$((warnings_count + 1))
  fi
  
  if echo "${headers}" | grep -qi "X-Frame-Options"; then
    success "X-Frame-Options header present"
    security_ok=$((security_ok + 1))
  else
    warning "X-Frame-Options header missing"
    warnings_count=$((warnings_count + 1))
  fi
  
  if echo "${headers}" | grep -qi "X-Content-Type-Options"; then
    success "X-Content-Type-Options header present"
    security_ok=$((security_ok + 1))
  else
    warning "X-Content-Type-Options header missing"
    warnings_count=$((warnings_count + 1))
  fi
  echo ""
  
  # Test 7: HTTPS enforcement
  info "Test 7: HTTPS enforcement"
  if [[ "${app_url}" == https://* ]]; then
    success "Using HTTPS"
  else
    warning "Not using HTTPS - ensure HTTPS Only is enabled in Azure"
    warnings_count=$((warnings_count + 1))
  fi
  echo ""
  
  # Test 8: 404 handling
  info "Test 8: 404 error handling"
  local http_code
  http_code=$(curl -fsS -o /dev/null -w "%{http_code}" "${app_url}/nonexistent-page-12345")
  if [[ "${http_code}" == "404" ]]; then
    success "404 errors handled correctly"
  else
    warning "404 may not be configured correctly (got HTTP ${http_code})"
    warnings_count=$((warnings_count + 1))
  fi
  echo ""
  
  # Summary
  echo "=============================================="
  if [[ $failed -eq 0 ]]; then
    success "Deployment verification complete!"
    if [[ $warnings_count -gt 0 ]]; then
      echo ""
      warning "$warnings_count warning(s) found (see above)"
    fi
    echo ""
    echo "Next Steps:"
    echo "  1. Test the public form: ${app_url}/orders"
    echo "  2. Test admin login: ${app_url}/admin/login"
    echo "     (Default credentials: admin / ChangeMe!2026)"
    echo "  3. Submit a test order with valid data"
    echo ""
    echo "If email notification failed, check:"
    echo "  - SMTP_HOST is set correctly"
    echo "  - SMTP_USERNAME and SMTP_PASSWORD are valid"
    echo "  - ORGANIZER_EMAIL is set to a valid address"
    echo ""
    exit 0
  else
    error "Deployment verification FAILED"
    echo ""
    echo "Troubleshooting:"
    echo "  1. Check app logs:"
    echo "     az webapp log tail --name WEBAPP_NAME --resource-group RESOURCE_GROUP"
    echo ""
    echo "  2. Verify Configuration > Application Settings in Azure Portal"
    echo ""
    echo "  3. Ensure DATABASE_URL is set correctly for Azure SQL"
    echo ""
    echo "  4. Check the startup script output:"
    echo "     az webapp log tail --name WEBAPP_NAME --resource-group RESOURCE_GROUP | tail -50"
    echo ""
    exit 1
  fi
}

main "$@"
