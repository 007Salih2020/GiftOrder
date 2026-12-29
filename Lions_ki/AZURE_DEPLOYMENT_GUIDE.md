# Azure Deployment Guide - Gift Order App

Complete step-by-step guide to deploy the Gift Order App to Azure App Service with Azure SQL Database.

## Table of Contents

1. [Prerequisites](#prerequisites)
2. [Quick Start (5 minutes)](#quick-start)
3. [Detailed Setup](#detailed-setup)
4. [Database Configuration](#database-configuration)
5. [Deployment Process](#deployment-process)
6. [Post-Deployment Verification](#post-deployment-verification)
7. [Troubleshooting](#troubleshooting)
8. [Architecture Overview](#architecture-overview)

---

## Prerequisites

### Required Tools

Install these on your local machine:

- **Azure CLI**: https://learn.microsoft.com/en-us/cli/azure/install-azure-cli
- **Docker Desktop**: https://www.docker.com/products/docker-desktop (includes buildx)
- **Git**: Already installed on macOS
- **Python 3.12+**: For local testing (optional but recommended)

### Azure Account

- Active Azure subscription (free tier works for initial testing)
- Permission to create resources (App Service, SQL Database, Container Registry)

### Verify Installation

```bash
az --version
docker --version
docker buildx version
git --version
```

---

## Quick Start

For experienced Azure users, here's the abbreviated process:

```bash
# 1. Create configuration
cp deploy.conf.example deploy.conf
# Edit deploy.conf with your Azure details

# 2. Deploy
./deploy.sh

# 3. Verify
./verify-deployment.sh
```

**See "Detailed Setup" below for step-by-step instructions.**

---

## Detailed Setup

### Step 1: Create Azure Resources

#### Option A: Using Bicep Template (Recommended)

```bash
# Set variables
RESOURCE_GROUP="gift-order-rg"
LOCATION="westeurope"
APP_NAME="gift-order-app"

# Create resource group
az group create \
  --name "${RESOURCE_GROUP}" \
  --location "${LOCATION}"

# Deploy Bicep template (creates App Service, SQL Database, Key Vault, etc.)
az deployment group create \
  --resource-group "${RESOURCE_GROUP}" \
  --template-file infrastructure/main.bicep \
  --parameters appName="${APP_NAME}" \
                sqlAdminLogin=giftadmin \
                sqlAdminPassword="YourStrongPassword123!" \
                deploySql=true \
                deployAppInsights=false
```

This creates:
- ✅ App Service Plan (Linux, B1 SKU)
- ✅ App Service (Python 3.12, HTTPS-only)
- ✅ Container Registry
- ✅ Azure SQL Database
- ✅ Key Vault with managed identity integration

#### Option B: Manual Azure Portal Setup

If you prefer the portal:

1. **Create Resource Group**: Portal → Resource Groups → Create
   - Name: `gift-order-rg`
   - Region: Choose your region

2. **Create Container Registry**: Portal → Container Registries → Create
   - Name: `giftorderacr` (must be globally unique)
   - SKU: Basic (cheapest)
   - Enable admin user: Yes

3. **Create App Service Plan**: Portal → App Service Plans → Create
   - Name: `gift-order-plan`
   - OS: Linux
   - SKU: B1 (Basic tier)

4. **Create App Service**: Portal → App Service → Create
   - Name: `gift-order-app` (must be globally unique; becomes part of URL)
   - Publish: Docker Container
   - OS: Linux
   - App Service Plan: Select the one you created
   - Container options: Single Container, Azure Container Registry
   - Enable HTTPS only: Yes

5. **Create Azure SQL Database** (optional but recommended for production):
   - Portal → SQL databases → Create
   - Server: Create new
   - Admin login: `giftadmin`
   - Admin password: Strong password (15+ chars with mixed case, numbers, symbols)
   - Database name: `giftorders`
   - Compute + storage: Basic tier

### Step 2: Get Your Azure Details

You'll need these values for `deploy.conf`:

```bash
# Get subscription ID
az account list --query "[].{name:name, id:id}" -o table

# Get resource group
az group list --query "[].name" -o table

# Get container registry name
az acr list --query "[].name" -o table

# Get web app name
az webapp list --query "[].name" -o table
```

### Step 3: Configure Deployment Script

```bash
# Copy the example config
cp deploy.conf.example deploy.conf

# Edit with your values
nano deploy.conf
# or
code deploy.conf
```

**Required values to change:**

| Variable | Value | Find with |
|---|---|---|
| `AZURE_SUBSCRIPTION_ID` | Your subscription ID | `az account list --query "[0].id" -o tsv` |
| `AZURE_RESOURCE_GROUP` | Your resource group | `az group list --query "[0].name" -o tsv` |
| `AZURE_REGISTRY_NAME` | Your container registry | `az acr list --query "[0].name" -o tsv` |
| `AZURE_WEBAPP_NAME` | Your web app name | `az webapp list --query "[0].name" -o tsv` |

---

## Database Configuration

### Important: .env vs Azure Settings

| Context | Database URL | Storage | Applies To |
|---|---|---|---|
| **Local Development** | `.env` file with SQLite | File on your machine | Your laptop/development |
| **Production (Azure)** | App Service Settings | Azure SQL Database | Cloud deployment |

**`.env` is for local development ONLY.** Azure production uses Application Settings configured in the Azure Portal.

### Production Database: Azure SQL

#### Option 1: SQL Database Created by Bicep Template

If you used the Bicep template above, the database is already created. Get the connection string:

```bash
# Get SQL Server name
az sql server list --resource-group gift-order-rg --query "[0].fullyQualifiedDomainName" -o tsv

# Get database name (should be "giftorders")
az sql db list --resource-group gift-order-rg --server SERVERNAME --query "[0].name" -o tsv
```

#### Option 2: Manual SQL Database Creation

```bash
RESOURCE_GROUP="gift-order-rg"
SERVER_NAME="giftorder-sql-$(date +%s)"
ADMIN_LOGIN="giftadmin"
ADMIN_PASSWORD="YourStrongPassword123!"

# Create SQL Server
az sql server create \
  --name "${SERVER_NAME}" \
  --resource-group "${RESOURCE_GROUP}" \
  --location westeurope \
  --admin-user "${ADMIN_LOGIN}" \
  --admin-password "${ADMIN_PASSWORD}"

# Create database
az sql db create \
  --name giftorders \
  --server "${SERVER_NAME}" \
  --resource-group "${RESOURCE_GROUP}" \
  --service-objective Basic
```

#### Build the DATABASE_URL

Once you have the SQL server and database, build the connection string:

```
mssql+pyodbc://USERNAME:PASSWORD@SERVER.database.windows.net:1433/DATABASE?driver=ODBC+Driver+18+for+SQL+Server&Encrypt=yes&TrustServerCertificate=no
```

**Replace:**
- `USERNAME`: Your SQL admin login (e.g., `giftadmin`)
- `PASSWORD`: Your SQL admin password
- `SERVER`: Your SQL server name (e.g., `giftorder-sql-1234567890`)
- `DATABASE`: Your database name (e.g., `giftorders`)

**Example:**
```
mssql+pyodbc://giftadmin:YourPassword123@giftorder-sql-1234567890.database.windows.net:1433/giftorders?driver=ODBC+Driver+18+for+SQL+Server&Encrypt=yes&TrustServerCertificate=no
```

---

## Deployment Process

### Step 1: Log In to Azure

```bash
az login --use-device-code
```

This opens a browser to authenticate. Once authenticated, you're ready to deploy.

### Step 2: Verify Configuration

Before deploying, test your configuration:

```bash
./deploy.sh --verify-only
```

This checks:
- ✅ All required tools are installed
- ✅ Azure CLI is authenticated
- ✅ Azure resources exist
- ✅ Configuration is valid

### Step 3: Run Deployment

```bash
./deploy.sh
```

The script will:

1. **Build Docker image** locally
   - Includes Python dependencies
   - Includes ODBC drivers for SQL Server
   - ~2-3 minutes

2. **Push to Azure Container Registry**
   - Uploads Docker image to your ACR
   - ~1-2 minutes depending on internet speed

3. **Update App Service**
   - Configures App Service to use new image
   - Restarts the web app

4. **Wait for startup**
   - Polls health endpoint (`/healthz`)
   - Times out after 5 minutes if app doesn't start
   - Shows when healthy

**Total time: 5-10 minutes**

### Step 4: Configure App Service Settings

The Docker image is now deployed, but it needs configuration. In **Azure Portal**:

1. Navigate to: **App Service** → **Your App Name** → **Configuration**

2. Click **+ New Application Setting** and add:

#### Critical Settings (Database)

```
DATABASE_URL = mssql+pyodbc://giftadmin:PASSWORD@server.database.windows.net:1433/giftorders?driver=ODBC+Driver+18+for+SQL+Server&Encrypt=yes&TrustServerCertificate=no
```

#### Critical Settings (App)

```
APP_ENV                  = production
APP_SECRET_KEY           = <generate new: python -c "import secrets; print(secrets.token_urlsafe(48))">
ADMIN_USERNAME           = admin
ADMIN_PASSWORD_HASH      = <generate: python scripts/create_admin_hash.py>
ORGANIZER_EMAIL          = your-email@yourdomain.com
COOKIE_SECURE            = true
ENABLE_HSTS              = true
```

#### Email Settings (Optional but Recommended)

```
SMTP_HOST                = smtp.gmail.com (for Gmail; adjust for your provider)
SMTP_PORT                = 587
SMTP_USERNAME            = your-email@gmail.com
SMTP_PASSWORD            = your-app-password (NOT your regular password)
SMTP_FROM_ADDRESS        = no-reply@yourdomain.com
SMTP_USE_TLS             = true
```

#### Organization Settings

```
BASE_URL                 = https://gift-order-app.azurewebsites.net
ORG_NAME                 = Lions Club (or your organization)
LOGO_URL                 = /static/logo.png
GIFT_OPTIONS             = Gift Basket,Coffee Set,Gift Card,Flowers,Custom Gift
```

#### Rate Limiting

```
RATE_LIMIT_ORDER         = 5/minute
RATE_LIMIT_ADMIN         = 5/minute
```

3. Click **Save** at the top of the Configuration page

4. The app will **restart automatically** with the new settings

### Step 5: Verify Deployment

Run the verification script:

```bash
./verify-deployment.sh https://gift-order-app.azurewebsites.net
```

Or let the script auto-detect from `deploy.conf`:

```bash
./verify-deployment.sh
```

This tests:
- ✅ Health endpoint responds
- ✅ Public form loads
- ✅ Admin login page loads
- ✅ Security headers present
- ✅ Static files serve
- ✅ 404 handling works

---

## Post-Deployment Verification

### Manual Testing

1. **Public Form**
   - Visit: `https://your-app.azurewebsites.net/`
   - Submit a test order
   - Should get confirmation page

2. **Admin Dashboard**
   - Visit: `https://your-app.azurewebsites.net/admin/login`
   - Username: `admin`
   - Password: The password you hashed in `ADMIN_PASSWORD_HASH`
   - Should see orders dashboard

3. **Email Notifications**
   - Submit a test order
   - Check if email arrives at `ORGANIZER_EMAIL`
   - If no email, check logs for SMTP errors

### View Application Logs

```bash
# Real-time logs
az webapp log tail --name gift-order-app --resource-group gift-order-rg

# Or view in portal: App Service → Log Stream
```

### Check Application Insights (if enabled)

Portal → Application Insights → Your Insights Resource

View:
- Requests
- Performance
- Exceptions
- Custom events

---

## Troubleshooting

### Issue: Application Error on Deployment

**Symptoms:** Generic "Application Error" in browser, blank page

**Solutions:**

1. **Check startup logs:**
   ```bash
   az webapp log tail --name gift-order-app --resource-group gift-order-rg
   ```
   Look for:
   - Database connection failures
   - Missing environment variables
   - ODBC driver errors

2. **Verify DATABASE_URL:**
   ```bash
   # Check the setting in portal or via CLI
   az webapp config appsettings list \
     --name gift-order-app \
     --resource-group gift-order-rg \
     --query "[?name=='DATABASE_URL']"
   ```

3. **Test database connectivity:**
   - SSH into the app container
   - Run: `python -c "from app.config import get_settings; from app.database import engine; engine.connect().close(); print('OK')"`

### Issue: Database Connection Timeout

**Symptoms:** App starts but database queries timeout

**Solutions:**

1. **Check SQL Server firewall:**
   - Portal → SQL Server → Firewalls and virtual networks
   - Add App Service's outbound IP:
     ```bash
     az webapp show --name gift-order-app --resource-group gift-order-rg --query outboundIpAddresses -o tsv
     ```

2. **Use Private Endpoint (recommended):**
   - Avoids internet exposure of database
   - Configure private connectivity between App Service and SQL

3. **Check DATABASE_URL format:**
   - Must include `?driver=ODBC+Driver+18+for+SQL+Server`
   - Must have `&Encrypt=yes`

### Issue: Email Not Sending

**Symptoms:** Orders submitted but no notification emails

**Solutions:**

1. **Check SMTP settings:**
   ```bash
   az webapp config appsettings list --name gift-order-app --resource-group gift-order-rg | grep SMTP
   ```

2. **Verify credentials:**
   - Gmail: Use App Password, not account password
   - Other providers: Check SMTP host/port

3. **Check logs for SMTP errors:**
   ```bash
   az webapp log tail --name gift-order-app --resource-group gift-order-rg | grep -i smtp
   ```

### Issue: Admin Login Always Fails

**Symptoms:** Correct credentials don't work

**Solutions:**

1. **Regenerate password hash:**
   ```bash
   python scripts/create_admin_hash.py
   ```
   Copy the output hash to `ADMIN_PASSWORD_HASH` setting

2. **Verify hash in App Settings:**
   ```bash
   az webapp config appsettings list \
     --name gift-order-app \
     --resource-group gift-order-rg \
     --query "[?name=='ADMIN_PASSWORD_HASH']"
   ```
   Should show the full bcrypt hash (starts with `$2b$`)

### Issue: Static Files (CSS, Images) Not Loading

**Symptoms:** Page loads but looks unstyled

**Solutions:**

1. **Check file permissions in Docker:**
   - Docker runs as non-root user
   - Files must be readable

2. **Verify files exist:**
   ```bash
   curl -I https://your-app.azurewebsites.net/static/styles.css
   # Should return 200 OK
   ```

---

## Architecture Overview

```
┌─────────────────────────────────────────────────────────────┐
│                    Your Local Machine                        │
├─────────────────────────────────────────────────────────────┤
│  Docker Build                                               │
│  (Dockerfile → Linux image with Python + ODBC drivers)      │
└──────────────────┬──────────────────────────────────────────┘
                   │
                   │ docker push
                   ▼
┌─────────────────────────────────────────────────────────────┐
│              Azure Container Registry (ACR)                 │
│  giftorderacr.azurecr.io/gift-order:v1                      │
└──────────────────┬──────────────────────────────────────────┘
                   │
                   │ pulls image
                   ▼
┌─────────────────────────────────────────────────────────────┐
│          Azure App Service (Linux Container)                │
│  ┌───────────────────────────────────────────────────────┐ │
│  │  FastAPI Application (gunicorn + uvicorn workers)     │ │
│  │  - Public form: /orders                              │ │
│  │  - Admin dashboard: /admin/orders                    │ │
│  │  - Health: /healthz                                 │ │
│  └──────────────────┬──────────────────────────────────┘ │
│                     │                                      │
│                     ├─→ Application Settings              │
│                     │   (DATABASE_URL, SMTP, etc.)       │
│                     │                                      │
│                     └─→ HTTPS (managed certificate)       │
└──────┬───────────────────────────────┬────────────────────┘
       │                               │
       │ connects                      │ pulls image
       ▼                               │
┌───────────────────┐    ┌────────────────────────────────┐
│  Azure SQL        │    │  Key Vault (optional)          │
│  Database         │    │  - Secrets (passwords)         │
│  - giftorders     │    │  - Connection strings          │
│  - orders table   │    │  - API keys                    │
└───────────────────┘    └────────────────────────────────┘
       ▲
       │ alembic migrations (auto on startup)
       │
  [Managed by: startup.sh in App Service]
```

---

## Advanced Topics

### Using Key Vault for Secrets

Instead of storing secrets in Application Settings, use Key Vault:

1. **Create secrets in Key Vault:**
   ```bash
   az keyvault secret set \
     --vault-name gift-order-kv \
     --name DATABASE-URL \
     --value "mssql+pyodbc://..."
   ```

2. **Reference in App Settings:**
   ```
   DATABASE_URL = @Microsoft.KeyVault(SecretUri=https://gift-order-kv.vault.azure.net/secrets/DATABASE-URL/)
   ```

App Service's Managed Identity automatically has permission (granted by Bicep template).

### Deployment Slots (Blue-Green Deployment)

For zero-downtime deployments:

```bash
# Create staging slot
az webapp deployment slot create \
  --name gift-order-app \
  --resource-group gift-order-rg \
  --slot staging

# Deploy to staging
# (edit deploy.conf to target staging slot, or manually configure)

# Test staging slot thoroughly

# Swap to production
az webapp deployment slot swap \
  --name gift-order-app \
  --resource-group gift-order-rg \
  --slot staging
```

### Autoscaling

Enable autoscaling for high traffic:

```bash
az monitor autoscale create \
  --resource-group gift-order-rg \
  --resource-type "Microsoft.Web/serverfarms" \
  --resource-name gift-order-plan \
  --min-count 1 \
  --max-count 5 \
  --count 2
```

### Custom Domain with SSL

```bash
# Add custom domain
az webapp config hostname add \
  --webapp-name gift-order-app \
  --resource-group gift-order-rg \
  --hostname gifts.example.org

# Create managed certificate
az webapp config ssl create \
  --resource-group gift-order-rg \
  --name gift-order-app \
  --hostname gifts.example.org
```

---

## Support & More Information

- **Azure CLI Docs**: https://learn.microsoft.com/en-us/cli/azure/
- **App Service**: https://learn.microsoft.com/en-us/azure/app-service/
- **SQL Database**: https://learn.microsoft.com/en-us/azure/azure-sql/
- **Container Registry**: https://learn.microsoft.com/en-us/azure/container-registry/
- **Bicep**: https://learn.microsoft.com/en-us/azure/azure-resource-manager/bicep/

---

## Quick Reference

### Common Commands

```bash
# View logs
az webapp log tail --name gift-order-app --resource-group gift-order-rg

# View settings
az webapp config appsettings list --name gift-order-app --resource-group gift-order-rg

# Restart app
az webapp restart --name gift-order-app --resource-group gift-order-rg

# SSH into container
az webapp create-remote-connection --name gift-order-app --resource-group gift-order-rg

# Delete resources
az group delete --name gift-order-rg --yes --no-wait
```

### Environment Variables Reference

See `deploy.conf.example` and comments for all available variables.

---

**Created**: July 2026  
**Version**: 1.0  
**Status**: Production-Ready
