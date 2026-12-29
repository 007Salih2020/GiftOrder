# Deployment Quick Checklist

## Pre-Deployment (Local Machine)

### Prerequisites Installed
- [ ] Azure CLI installed and working: `az --version`
- [ ] Docker Desktop installed: `docker --version`
- [ ] Docker buildx available: `docker buildx version`
- [ ] Python 3.12+ (for running `scripts/create_admin_hash.py`)

### Local Testing (Optional but Recommended)
- [ ] Run tests: `python -m pytest tests/ -q`
- [ ] Start local app: `./start.sh` (works on localhost:8000)
- [ ] Test public form
- [ ] Test admin login (default: admin/ChangeMe!2026)

---

## Azure Resources Setup

### Create Resources (Choose One)

**Option A: Bicep Template (Recommended)**
```bash
az group create --name gift-order-rg --location westeurope
az deployment group create \
  --resource-group gift-order-rg \
  --template-file infrastructure/main.bicep \
  --parameters appName=gift-order-app sqlAdminPassword="YourStrongPassword123!"
```

**Option B: Manual Portal Setup**
- [ ] Create Resource Group
- [ ] Create Container Registry (Basic SKU)
- [ ] Create App Service Plan (Linux, B1)
- [ ] Create App Service (Docker Container, Linux)
- [ ] Create SQL Database (Basic tier)

---

## Configuration Setup

### Create deploy.conf
```bash
cp deploy.conf.example deploy.conf
```

### Fill In deploy.conf

Get these values with:
```bash
# Subscription ID
az account list --query "[0].id" -o tsv

# Resource group
az group list --query "[0].name" -o tsv

# Container registry
az acr list --query "[0].name" -o tsv

# Web app
az webapp list --query "[0].name" -o tsv
```

Then edit `deploy.conf`:
- [ ] `AZURE_SUBSCRIPTION_ID` = your subscription
- [ ] `AZURE_RESOURCE_GROUP` = your resource group
- [ ] `AZURE_REGISTRY_NAME` = your ACR name
- [ ] `AZURE_WEBAPP_NAME` = your app service name
- [ ] `AZURE_REGISTRY_REPOSITORY` = gift-order

### Test Configuration
```bash
./deploy.sh --verify-only
```

---

## Deployment

### Run Deployment
```bash
./deploy.sh
```

This will:
1. Build Docker image (~2-3 min)
2. Push to Azure Container Registry (~1-2 min)
3. Update App Service
4. Wait for app to start
5. Show URL when complete

**Total time: 5-10 minutes**

---

## Post-Deployment Configuration

### In Azure Portal: App Service → Configuration → Application Settings

#### Critical Settings

| Setting | Value | How to Generate |
|---------|-------|-----------------|
| `DATABASE_URL` | `mssql+pyodbc://giftadmin:PASSWORD@server.database.windows.net:1433/giftorders?driver=ODBC+Driver+18+for+SQL+Server&Encrypt=yes&TrustServerCertificate=no` | From SQL Database details |
| `APP_ENV` | `production` | Fixed value |
| `APP_SECRET_KEY` | Random 48-char string | `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `ADMIN_USERNAME` | `admin` | Fixed value |
| `ADMIN_PASSWORD_HASH` | Bcrypt hash | `python scripts/create_admin_hash.py` |
| `ORGANIZER_EMAIL` | your-email@domain.com | Your email |
| `COOKIE_SECURE` | `true` | Fixed value |
| `ENABLE_HSTS` | `true` | Fixed value |

#### Email Settings (Optional)

| Setting | Value | Notes |
|---------|-------|-------|
| `SMTP_HOST` | smtp.gmail.com | Or your email provider |
| `SMTP_PORT` | 587 | Standard SMTP port |
| `SMTP_USERNAME` | your-email@gmail.com | Your email address |
| `SMTP_PASSWORD` | App Password (not account password) | For Gmail: create in Account Security |
| `SMTP_FROM_ADDRESS` | no-reply@yourdomain.com | Sender address |
| `SMTP_USE_TLS` | true | Always use TLS for security |

#### Organization Settings

| Setting | Value |
|---------|-------|
| `ORG_NAME` | Lions Club (or your organization) |
| `LOGO_URL` | /static/logo.png |
| `GIFT_OPTIONS` | Gift Basket,Coffee Set,Gift Card,Flowers,Custom Gift |
| `BASE_URL` | https://your-app-name.azurewebsites.net |
| `RATE_LIMIT_ORDER` | 5/minute |
| `RATE_LIMIT_ADMIN` | 5/minute |

#### Click "Save"
App will restart automatically with new settings

---

## Verification

### Run Verification Script
```bash
./verify-deployment.sh https://your-app-name.azurewebsites.net
```

Or auto-detect from deploy.conf:
```bash
./verify-deployment.sh
```

### Manual Testing

- [ ] Public form loads: https://your-app.azurewebsites.net/
- [ ] Admin login page: https://your-app.azurewebsites.net/admin/login
- [ ] Submit test order
- [ ] Check email notification (if SMTP configured)
- [ ] Admin can view orders
- [ ] Admin can change order status
- [ ] Health endpoint: https://your-app.azurewebsites.net/healthz

### Check Logs
```bash
az webapp log tail --name gift-order-app --resource-group gift-order-rg
```

---

## Troubleshooting

### App shows "Application Error"

1. Check startup logs:
   ```bash
   az webapp log tail --name gift-order-app --resource-group gift-order-rg
   ```

2. Verify DATABASE_URL is set correctly:
   - Must start with `mssql+pyodbc://`
   - Format: `mssql+pyodbc://user:pass@server.database.windows.net:1433/db?driver=ODBC+Driver+18+for+SQL+Server&Encrypt=yes&TrustServerCertificate=no`

3. Check SQL Server firewall:
   - SQL Server → Firewalls and virtual networks
   - Add App Service outbound IPs

### Admin login fails

1. Regenerate password hash:
   ```bash
   python scripts/create_admin_hash.py
   ```

2. Update `ADMIN_PASSWORD_HASH` setting in Azure Portal

3. App will restart automatically

### Email not sending

1. Verify SMTP settings in Application Settings
2. Gmail: Use App Password, not account password
3. Check logs for SMTP errors:
   ```bash
   az webapp log tail --name gift-order-app --resource-group gift-order-rg | grep -i smtp
   ```

### Static files (CSS/images) not loading

1. Check file permissions in Docker
2. Test directly:
   ```bash
   curl -I https://your-app.azurewebsites.net/static/styles.css
   # Should return 200 OK
   ```

---

## Redeployment (After Code Changes)

When you update the code and want to redeploy:

```bash
# 1. Commit and push to git
git add .
git commit -m "Your changes"
git push

# 2. Update deploy.conf if needed (usually just change IMAGE_TAG)
# Example: AZURE_IMAGE_TAG="v2"

# 3. Redeploy
./deploy.sh

# 4. Verify
./verify-deployment.sh
```

---

## Useful Commands

```bash
# View all settings
az webapp config appsettings list --name gift-order-app --resource-group gift-order-rg

# Update a single setting
az webapp config appsettings set \
  --name gift-order-app \
  --resource-group gift-order-rg \
  --settings RATE_LIMIT_ORDER="10/minute"

# Restart app
az webapp restart --name gift-order-app --resource-group gift-order-rg

# SSH into container
az webapp create-remote-connection --name gift-order-app --resource-group gift-order-rg

# View all resources in resource group
az resource list --resource-group gift-order-rg --output table

# Delete everything (WARNING: irreversible)
az group delete --name gift-order-rg --yes --no-wait
```

---

## Security Checklist

- [ ] HTTPS-only enabled (App Service → Configuration → HTTPS only)
- [ ] ADMIN_PASSWORD_HASH is a strong bcrypt hash (12+ rounds)
- [ ] APP_SECRET_KEY is a random 48+ character string
- [ ] SMTP_PASSWORD is not the account password (use App Password for Gmail)
- [ ] DATABASE connection uses HTTPS/Encrypt
- [ ] Firewall restricts SQL access to App Service IP
- [ ] No secrets committed to git
- [ ] `.env` is in `.gitignore`
- [ ] `deploy.conf` is in `.gitignore`

---

## Performance & Scaling

### Monitor Performance
- Portal → Application Insights → Performance

### Enable Autoscaling
```bash
az monitor autoscale create \
  --resource-group gift-order-rg \
  --resource-type "Microsoft.Web/serverfarms" \
  --resource-name gift-order-plan \
  --min-count 1 \
  --max-count 5 \
  --count 2
```

### Upgrade App Service Plan
- If B1 is too slow, upgrade to B2 or higher via Portal

---

## Database Backups & Recovery

### Manual SQL Backup
```bash
az sql db export \
  --server giftorder-sql-server \
  --database giftorders \
  --admin-user giftadmin \
  --admin-password YourPassword \
  --storage-key "StorageAccountKey" \
  --storage-uri "https://yourstorage.blob.core.windows.net/backups/giftorders.bacpac"
```

### Automatic Backups
- Azure SQL automatically keeps 7-35 day backups (depends on tier)
- Portal → SQL Database → Backups

---

## Next Steps After Successful Deployment

1. **Send test orders** through the public form
2. **Verify email notifications** are received
3. **Test admin dashboard** functionality
4. **Export orders to CSV** via admin dashboard
5. **Monitor application logs** regularly
6. **Plan backup/disaster recovery** strategy
7. **Configure custom domain** if needed
8. **Set up monitoring/alerts** for production

---

**Last Updated**: July 2026  
**Ready for Production**: ✓
