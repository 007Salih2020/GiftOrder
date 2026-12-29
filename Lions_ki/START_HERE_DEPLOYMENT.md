# 🚀 START HERE - Azure Deployment Guide

## Welcome! Ready to Deploy to Azure?

This guide will help you deploy the Gift Order App to Azure in about **30-45 minutes**.

### What You'll Get

After following this guide, you'll have:
- ✅ Live web application accessible via HTTPS
- ✅ Secure admin dashboard with login
- ✅ Orders saved to Azure SQL Database
- ✅ Email notifications when orders arrive
- ✅ Admin can view, filter, and export orders
- ✅ Professional security (HTTPS, HSTS, CSP, rate limiting)

---

## Quick Prerequisites Check

Run this to verify you have everything:

```bash
# Check if tools are installed
az --version                    # Should show version number
docker --version               # Should show version number
docker buildx version          # Should show version number
git --version                  # Should show version number
python3 --version              # Should show version number
```

If any command is missing, install it:
- **Azure CLI**: https://learn.microsoft.com/en-us/cli/azure/install-azure-cli
- **Docker**: https://www.docker.com/products/docker-desktop
- **Python**: https://www.python.org/downloads/

---

## The Deployment Path

Choose your experience level:

### 🟢 Experienced Azure Users
→ Skip to **[Quick Deploy](#quick-deploy)** below

### 🟡 Some Azure Experience
→ Read **[Detailed Workflow](#detailed-workflow)** section

### 🔴 New to Azure
→ Read **[Complete Setup](#complete-setup)** section, then follow the workflow

---

## Quick Deploy

For experienced users (5 min):

```bash
# 1. Create resources with Bicep
az group create --name gift-order-rg --location westeurope
az deployment group create \
  --resource-group gift-order-rg \
  --template-file infrastructure/main.bicep \
  --parameters appName=gift-order-app sqlAdminPassword="YourStrongPassword123!"

# 2. Configure deployment
cp deploy.conf.example deploy.conf
# Edit with your subscription ID, resource group, registry, webapp names

# 3. Deploy
./deploy.sh --verify-only    # Test first
./deploy.sh                   # Run deployment

# 4. Configure database (in Azure Portal)
# App Service → Configuration → Application Settings
# Add: DATABASE_URL + other settings (see DEPLOYMENT_QUICK_CHECKLIST.md)
# Click Save

# 5. Verify
./verify-deployment.sh

# 6. Done! Visit https://gift-order-app.azurewebsites.net
```

---

## Detailed Workflow

Follow these 7 steps. Time estimate: 30-45 minutes.

### Step 1: Create Azure Resources (5-10 min)

**Using Bicep (Recommended)**:
```bash
az group create --name gift-order-rg --location westeurope

az deployment group create \
  --resource-group gift-order-rg \
  --template-file infrastructure/main.bicep \
  --parameters appName=gift-order-app \
                sqlAdminPassword="YourStrongPassword123!" \
                deploySql=true
```

**Or manually** in Azure Portal:
1. Create Resource Group: `gift-order-rg`
2. Create Container Registry: `giftorderacr` (must be globally unique)
3. Create App Service Plan: Linux, B1 SKU
4. Create App Service: Docker Container, link to plan above
5. Create SQL Database: Basic tier, database name `giftorders`

✅ **Done**: Infrastructure ready

---

### Step 2: Configure Deployment Script (5 min)

```bash
# Copy the template
cp deploy.conf.example deploy.conf

# Edit with your details (use: code deploy.conf or nano deploy.conf)
# Edit these values:
#   AZURE_SUBSCRIPTION_ID    ← Get with: az account list --query "[0].id" -o tsv
#   AZURE_RESOURCE_GROUP     ← Should be: gift-order-rg
#   AZURE_REGISTRY_NAME      ← Get with: az acr list --query "[0].name" -o tsv
#   AZURE_WEBAPP_NAME        ← Get with: az webapp list --query "[0].name" -o tsv
#   AZURE_REGISTRY_REPOSITORY ← Keep as: gift-order
```

**Example deploy.conf after editing**:
```
AZURE_SUBSCRIPTION_ID="27320543-d2ea-4fd5-b361-0145cc56934b"
AZURE_RESOURCE_GROUP="gift-order-rg"
AZURE_REGISTRY_NAME="giftorderacr"
AZURE_WEBAPP_NAME="gift-order-app"
AZURE_REGISTRY_REPOSITORY="gift-order"
```

✅ **Done**: Configuration ready

---

### Step 3: Verify Configuration (1 min)

Test that everything is configured before deploying:

```bash
./deploy.sh --verify-only
```

You should see green checkmarks:
```
✓ Azure CLI authenticated
✓ Docker found
✓ Subscription accessible
✓ Resource group exists
✓ Container registry exists
✓ Web app exists
Configuration verified successfully
```

If there are errors, fix them before proceeding.

✅ **Done**: Configuration verified

---

### Step 4: Run Deployment (5-10 min)

```bash
./deploy.sh
```

Watch the output:
```
[Building Docker image...]                    (2-3 minutes)
[Pushing to Azure Container Registry...]      (1-2 minutes)
[Updating App Service...]                     (1 minute)
[Waiting for app to start...]                 (1-2 minutes)

Web App URL: https://gift-order-app.azurewebsites.net
Public Form: https://gift-order-app.azurewebsites.net/
Admin Login: https://gift-order-app.azurewebsites.net/admin/login
```

✅ **Done**: App deployed

---

### Step 5: Configure Database (5 min) 🔴 **CRITICAL**

The app is now running but needs to know where the database is.

1. Open **Azure Portal** → Search for "gift-order-app" (your web app)
2. Click on your app
3. In the left menu: **Configuration** → **Application Settings**
4. Click **+ New Application Setting** and add these:

**Required Settings**:

| Name | Value | Notes |
|------|-------|-------|
| `DATABASE_URL` | `mssql+pyodbc://giftadmin:YOURPASSWORD@YOUR-SERVER.database.windows.net:1433/giftorders?driver=ODBC+Driver+18+for+SQL+Server&Encrypt=yes&TrustServerCertificate=no` | Replace YOURPASSWORD and YOUR-SERVER |
| `APP_ENV` | `production` | Fixed value |
| `APP_SECRET_KEY` | (random string) | Generate: `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `ADMIN_USERNAME` | `admin` | Fixed value |
| `ADMIN_PASSWORD_HASH` | (bcrypt hash) | Generate: `python scripts/create_admin_hash.py` then copy output |
| `ORGANIZER_EMAIL` | your-email@domain.com | Where order notifications go |
| `COOKIE_SECURE` | `true` | Fixed value |
| `ENABLE_HSTS` | `true` | Fixed value |

**Optional But Recommended**:

| Name | Value |
|------|-------|
| `SMTP_HOST` | `smtp.gmail.com` (or your email provider) |
| `SMTP_PORT` | `587` |
| `SMTP_USERNAME` | your-email@gmail.com |
| `SMTP_PASSWORD` | (Gmail App Password - not your account password) |
| `SMTP_FROM_ADDRESS` | no-reply@yourdomain.com |
| `SMTP_USE_TLS` | `true` |
| `BASE_URL` | `https://gift-order-app.azurewebsites.net` |
| `ORG_NAME` | `Lions Club` (or your organization) |
| `GIFT_OPTIONS` | `Gift Basket,Coffee Set,Gift Card,Flowers,Custom Gift` |

5. Click **Save** at the top
6. App will automatically restart

✅ **Done**: Database configured, app restarted

---

### Step 6: Verify Deployment (2 min)

```bash
./verify-deployment.sh https://gift-order-app.azurewebsites.net
```

Or let it auto-detect from deploy.conf:
```bash
./verify-deployment.sh
```

You should see:
```
✓ Health check passed
✓ Public form loads
✓ Landing page loads
✓ Admin login page loads
✓ Static CSS loads
✓ Security headers present
✓ HTTPS enforcement
✓ 404 errors handled correctly

Deployment verification complete!
```

✅ **Done**: All systems verified

---

### Step 7: Manual Testing (5 min)

Now test the actual functionality:

1. **Visit the public form**
   - Open: https://gift-order-app.azurewebsites.net/
   - Check that the page loads and looks professional
   - Check that logo/styles load

2. **Test admin login**
   - Open: https://gift-order-app.azurewebsites.net/admin/login
   - Username: `admin`
   - Password: (the password you generated in `ADMIN_PASSWORD_HASH`)
   - Click Login

3. **Submit a test order**
   - Open: https://gift-order-app.azurewebsites.net/orders
   - Fill out the form with test data:
     - Full Name: Test User
     - Email: your-email@domain.com
     - Gift Choice: Select from dropdown
     - Quantity: 2
     - Shipping Address: 123 Main St, Anytown
     - Consent: Check the box
   - Click Submit
   - Should see a confirmation page with Order ID

4. **Check email notification** (if you set up SMTP)
   - Check your `ORGANIZER_EMAIL` inbox
   - Should have email with order details
   - If no email: Check logs with `az webapp log tail --name gift-order-app --resource-group gift-order-rg | grep -i smtp`

5. **View order in admin dashboard**
   - Login to admin again
   - Should see the order you just submitted
   - Try changing the status: new → pending → fulfilled
   - Try exporting orders to CSV

✅ **Done**: Everything working!

---

## Complete Setup (For New Azure Users)

### Understanding the Architecture

```
Your Laptop
    ↓
[You run: ./deploy.sh]
    ↓
[Docker builds image]
    ↓
[Pushed to Azure Container Registry]
    ↓
Azure App Service (where your app runs)
    ↓
Azure SQL Database (where orders are stored)
    ↓
Email (SMTP - sends order notifications)
```

### Understanding .env vs Azure Settings

**LOCAL DEVELOPMENT (.env file)**:
```
# This file is for your laptop only
# Never commit to git
DATABASE_URL=sqlite:///./gift_orders.db
```

**PRODUCTION (Azure Portal)**:
```
# These are set in Azure, not in .env
# Each environment has its own settings
DATABASE_URL=mssql+pyodbc://...
```

Why separate? Because:
- Development uses SQLite (simple, file-based)
- Production uses Azure SQL (robust, secure)
- Each environment needs different settings
- Secrets are never in the code

---

## If Something Goes Wrong

### App shows "Application Error"

```bash
# Check the logs to see what failed
az webapp log tail --name gift-order-app --resource-group gift-order-rg

# Common issues:
# - DATABASE_URL not set or format wrong
# - ADMIN_PASSWORD_HASH is empty
# - SMTP settings wrong (but shouldn't block app startup)
```

### Database connection fails

```bash
# 1. Verify DATABASE_URL is set
az webapp config appsettings list --name gift-order-app --resource-group gift-order-rg | grep DATABASE_URL

# 2. Check SQL Server firewall
# Portal → SQL Server → Firewalls and virtual networks
# Add App Service outbound IPs

# 3. SSH into app and test
az webapp create-remote-connection --name gift-order-app --resource-group gift-order-rg
python -c "from app.database import engine; engine.connect(); print('OK')"
```

### Admin login fails

```bash
# Regenerate password hash
python scripts/create_admin_hash.py

# Update ADMIN_PASSWORD_HASH in Azure Portal
# App will restart automatically
```

### More help?

See **AZURE_DEPLOYMENT_GUIDE.md** for comprehensive troubleshooting.

---

## Next: Keep It Running

### Monitor the app

```bash
# View logs
az webapp log tail --name gift-order-app --resource-group gift-order-rg

# Check health
curl https://gift-order-app.azurewebsites.net/healthz
```

### Regular maintenance

- ✅ Check logs daily
- ✅ Monitor for errors
- ✅ Review orders regularly
- ✅ Test password change occasionally
- ✅ Backup database regularly

### Update code

When you make code changes:

```bash
# 1. Test locally (optional)
./start.sh

# 2. Commit to git
git add .
git commit -m "Your changes"
git push

# 3. Redeploy
./deploy.sh

# 4. Verify
./verify-deployment.sh
```

---

## Documentation Files

| File | Purpose |
|------|---------|
| **DEPLOYMENT_WORKFLOW.md** | Visual guide with diagrams and decision trees |
| **DEPLOYMENT_QUICK_CHECKLIST.md** | Quick reference with settings and commands |
| **AZURE_DEPLOYMENT_GUIDE.md** | Complete guide with all details and troubleshooting |
| **DEPLOYMENT_SUMMARY.md** | Overview of all changes made |

---

## Support Resources

| Question | Answer |
|----------|--------|
| How do I get my subscription ID? | `az account list --query "[0].id" -o tsv` |
| How do I find my resource group? | `az group list --query "[0].name" -o tsv` |
| How do I check logs? | `az webapp log tail --name gift-order-app --resource-group gift-order-rg` |
| How do I restart the app? | `az webapp restart --name gift-order-app --resource-group gift-order-rg` |
| How do I delete everything? | `az group delete --name gift-order-rg --yes` (WARNING: irreversible) |

---

## You're Ready!

### Summary of what you'll do:

1. ✅ Create Azure resources (5-10 min)
2. ✅ Configure deployment (5 min)
3. ✅ Verify configuration (1 min)
4. ✅ Run deployment (5-10 min)
5. ✅ Configure database (5 min)
6. ✅ Verify app (2 min)
7. ✅ Test manually (5 min)

**Total: ~30-45 minutes to go live! 🎉**

---

## Ready? Let's Go!

```bash
# Step 1: Create resources
az group create --name gift-order-rg --location westeurope
az deployment group create \
  --resource-group gift-order-rg \
  --template-file infrastructure/main.bicep \
  --parameters appName=gift-order-app sqlAdminPassword="Strong123!"

# Step 2: Configure
cp deploy.conf.example deploy.conf
# Edit deploy.conf with your values

# Step 3-4: Deploy
./deploy.sh

# Step 5: Configure in Azure Portal
# (Set DATABASE_URL and other settings)

# Step 6-7: Verify
./verify-deployment.sh

# Done! Visit your app at https://your-app-name.azurewebsites.net
```

---

**Questions?** Check the [Documentation Files](#documentation-files) above.

**Ready?** Follow the [Detailed Workflow](#detailed-workflow) above!

Good luck! 🚀
