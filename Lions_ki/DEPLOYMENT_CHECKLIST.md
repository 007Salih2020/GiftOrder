# Azure Deployment Checklist

## Prerequisites

Before deploying to Azure App Service, ensure these steps are completed:

### 1. Database Setup

- [ ] **Create Azure SQL Database** (or use SQLite if testing locally)
  - Use the Bicep template or Azure Portal
  - Record the connection string

- [ ] **Set DATABASE_URL** in App Service > Configuration > Application Settings
  - Format for Azure SQL:
    ```
    mssql+pyodbc://USERNAME:PASSWORD@SERVER.database.windows.net:1433/DATABASE?driver=ODBC+Driver+18+for+SQL+Server&Encrypt=yes&TrustServerCertificate=no
    ```
  - Replace `USERNAME`, `PASSWORD`, `SERVER`, `DATABASE` with your actual values
  - ⚠️ Use Key Vault for secrets instead of hardcoding:
    ```
    mssql+pyodbc://USERNAME:PASSWORD@@Microsoft.KeyVault(SecretUri=https://VAULTNAME.vault.azure.net/secrets/DATABASE_URL/)
    ```

### 2. Application Settings

Set these in App Service > Configuration > Application Settings:

```
APP_ENV                    = production
APP_SECRET_KEY             = [strong 48-char random string from: python -c "import secrets; print(secrets.token_urlsafe(48))"]
ADMIN_USERNAME             = admin
ADMIN_PASSWORD_HASH        = [bcrypt hash from: python scripts/create_admin_hash.py]
ORGANIZER_EMAIL            = organizer@yourdomain.com
COOKIE_SECURE              = true
ENABLE_HSTS                = true
SMTP_HOST                  = [your SMTP server]
SMTP_PORT                  = 587
SMTP_USERNAME              = [your SMTP username]
SMTP_PASSWORD              = [your SMTP password - use Key Vault reference]
SMTP_FROM_ADDRESS          = no-reply@yourdomain.com
BASE_URL                   = https://your-app-name.azurewebsites.net
ORG_NAME                   = [Your Organization Name]
LOGO_URL                   = /static/logo.png
GIFT_OPTIONS               = [comma-separated list of gifts]
AZURE_KEY_VAULT_URL        = https://your-vault.vault.azure.net/
```

### 3. Startup Command

Set in App Service > Configuration > General Settings:

- **Startup Command:** `bash startup.sh`

### 4. Networking & Firewall

- [ ] **App Service Outbound IP Whitelist** (if using IP-based firewall on SQL Database)
  - Find App Service outbound IPs: Settings > Properties > Additional Outbound IP Addresses
  - Add them to Azure SQL Database > Firewall Rules

- [ ] **Private Endpoint** (recommended for production)
  - Configure a private endpoint between App Service and Azure SQL
  - Add App Service's Managed Identity to SQL Database access

### 5. HTTPS & Custom Domain

- [ ] **HTTPS Only** is enforced in the Bicep template (already set)
- [ ] **Custom Domain** (optional but recommended)
  - Add custom domain in App Service > Custom Domains
  - Managed certificate is automatic

### 6. Testing Before Deployment

- [ ] Run tests locally:
  ```bash
  python -m pytest tests/ -v
  ```

- [ ] Test with Azure SQL locally using Docker:
  ```bash
  # First, create a local test database or use connection string
  DATABASE_URL="mssql+pyodbc://user:pass@localhost/testdb?driver=ODBC+Driver+18+for+SQL+Server" \
  python -m pytest tests/ -v
  ```

- [ ] Test the Docker image locally:
  ```bash
  docker build -t gift-order-app .
  docker run -e APP_ENV=test -e DATABASE_URL="sqlite:///./test.db" gift-order-app
  ```

### 7. Deployment

- [ ] **With Bicep:**
  ```bash
  az group create --name gift-order-rg --location westeurope
  az deployment group create \
    --resource-group gift-order-rg \
    --template-file infrastructure/main.bicep \
    --parameters appName=gift-order-app sqlAdminPassword="YourStrongPassword123!"
  ```

- [ ] **Deploy code via ZIP:**
  ```bash
  zip -r deploy.zip . -x "venv/*" ".git/*" "*.pyc" "__pycache__/*"
  az webapp deploy \
    --name gift-order-app \
    --resource-group gift-order-rg \
    --src-path deploy.zip \
    --type zip
  ```

### 8. Post-Deployment Verification

- [ ] Test the app:
  ```bash
  curl -I https://gift-order-app.azurewebsites.net/healthz
  # Should return 200 OK
  ```

- [ ] Check logs for startup errors:
  ```bash
  az webapp log tail --name gift-order-app --resource-group gift-order-rg
  ```

- [ ] Verify public form loads: `https://gift-order-app.azurewebsites.net/`
- [ ] Verify admin login works: `https://gift-order-app.azurewebsites.net/admin/login`
- [ ] Test order submission with email notification
- [ ] Check admin dashboard loads and shows orders

### 9. Monitoring & Debugging

- [ ] **Application Insights** (optional but recommended)
  - Enable in app via `APPLICATIONINSIGHTS_CONNECTION_STRING`
  - Monitor requests, errors, performance

- [ ] **View Real-Time Logs:**
  ```bash
  az webapp log tail --name gift-order-app --resource-group gift-order-rg
  ```

- [ ] **Check App Service Health:**
  - Azure Portal > App Service > Health Check
  - Set path to `/healthz`

### 10. Security Review

- [ ] No secrets committed to git (check `.gitignore`)
- [ ] All sensitive values use Key Vault references
- [ ] HSTS is enabled (`ENABLE_HSTS=true`)
- [ ] HTTPS only is enforced
- [ ] Admin password hash is strong (bcrypt with 12+ rounds)
- [ ] Rate limiting is configured
- [ ] CORS/CSP headers are strict

## Troubleshooting

### Application Error on startup

**Check startup logs:**
```bash
az webapp log tail --name gift-order-app --resource-group gift-order-rg
```

**Common issues:**
1. **"Database connection failed"** - Check `DATABASE_URL` format and credentials
2. **"ODBC driver not found"** - Ensure Docker image installs `msodbcsql18`
3. **"Migrations timed out"** - Database may be unreachable; check firewall rules
4. **"pyodbc not found"** - Ensure `pyodbc==5.2.0` is uncommented in `requirements.txt`

### Database connectivity after deployment

```bash
# SSH into the app and test the connection
az webapp create-remote-connection --name gift-order-app --resource-group gift-order-rg

# Inside the SSH session:
python -c "from app.config import get_settings; from app.database import engine; engine.connect().close(); print('OK')"
```

### Redeploy after fixes

```bash
# Pull latest code
git pull

# Create deployment package
zip -r deploy.zip . -x "venv/*" ".git/*" "*.pyc" "__pycache__/*"

# Redeploy
az webapp deploy \
  --name gift-order-app \
  --resource-group gift-order-rg \
  --src-path deploy.zip \
  --type zip

# Check logs
az webapp log tail --name gift-order-app --resource-group gift-order-rg
```

## Database Migrations

Alembic runs automatically on each startup. To apply custom migrations:

```bash
# Create a new migration after updating models.py
alembic revision --autogenerate -m "description of change"

# Review the migration file in alembic/versions/
# Push code to trigger deployment, which will run the migration
```

## Key Vault Integration (Advanced)

Instead of hardcoding secrets, use Key Vault references:

1. Create secrets in Key Vault:
   ```bash
   az keyvault secret set --vault-name gift-order-kv --name APP-SECRET-KEY --value "..."
   az keyvault secret set --vault-name gift-order-kv --name ADMIN-PASSWORD-HASH --value "..."
   az keyvault secret set --vault-name gift-order-kv --name DATABASE-URL --value "..."
   ```

2. Reference in App Service settings:
   ```
   APP_SECRET_KEY = @Microsoft.KeyVault(SecretUri=https://gift-order-kv.vault.azure.net/secrets/APP-SECRET-KEY/)
   ADMIN_PASSWORD_HASH = @Microsoft.KeyVault(SecretUri=https://gift-order-kv.vault.azure.net/secrets/ADMIN-PASSWORD-HASH/)
   DATABASE_URL = @Microsoft.KeyVault(SecretUri=https://gift-order-kv.vault.azure.net/secrets/DATABASE-URL/)
   ```

3. The App Service's Managed Identity is already granted `Key Vault Secrets User` by the Bicep template.
