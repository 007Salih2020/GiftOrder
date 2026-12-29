# Deployment Workflow - Visual Guide

## Overview Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                    DEPLOYMENT WORKFLOW                              │
└─────────────────────────────────────────────────────────────────────┘

                       START HERE
                           ↓
        ┌──────────────────────────────────┐
        │  1. SETUP AZURE RESOURCES        │  (5-10 min)
        │  - Create resource group         │
        │  - Create registry, app service  │
        │  - Create SQL database           │
        └──────────────────────────────────┘
                           ↓
        ┌──────────────────────────────────┐
        │  2. CONFIGURE DEPLOYMENT         │  (5 min)
        │  - cp deploy.conf.example        │
        │  - Edit deploy.conf with your    │
        │    Azure details                 │
        └──────────────────────────────────┘
                           ↓
        ┌──────────────────────────────────┐
        │  3. VERIFY CONFIGURATION         │  (1 min)
        │  - ./deploy.sh --verify-only     │
        │  - Checks all prerequisites      │
        └──────────────────────────────────┘
                           ↓
        ┌──────────────────────────────────┐
        │  4. RUN DEPLOYMENT               │  (5-10 min)
        │  - ./deploy.sh                   │
        │  - Build Docker image            │
        │  - Push to registry              │
        │  - Update App Service            │
        └──────────────────────────────────┘
                           ↓
        ┌──────────────────────────────────┐
        │  5. CONFIGURE DATABASE (CRITICAL)│  (5 min)
        │  - Azure Portal settings         │
        │  - Add DATABASE_URL              │
        │  - Add app configuration         │
        └──────────────────────────────────┘
                           ↓
        ┌──────────────────────────────────┐
        │  6. VERIFY DEPLOYMENT            │  (2 min)
        │  - ./verify-deployment.sh        │
        │  - Tests all endpoints           │
        │  - Checks security headers       │
        └──────────────────────────────────┘
                           ↓
        ┌──────────────────────────────────┐
        │  7. MANUAL TESTING               │  (5 min)
        │  - Visit public form             │
        │  - Test admin login              │
        │  - Submit test order             │
        │  - Check email notification      │
        └──────────────────────────────────┘
                           ↓
                      ✅ DONE
```

---

## Step-by-Step Workflow

### STEP 1: Setup Azure Resources (5-10 minutes)

**What**: Create the Azure infrastructure (App Service, Database, Registry)

**How (Bicep - Recommended)**:
```bash
az group create --name gift-order-rg --location westeurope

az deployment group create \
  --resource-group gift-order-rg \
  --template-file infrastructure/main.bicep \
  --parameters appName=gift-order-app sqlAdminPassword="Strong123!"
```

**Or (Manual Portal)**: 
- Create: Resource Group → Container Registry → App Service → SQL Database

**Result**:
- ✅ Resource group created
- ✅ Container registry available
- ✅ App Service running (no image yet)
- ✅ SQL Database ready

---

### STEP 2: Configure Deployment (5 minutes)

**What**: Tell the deployment script your Azure details

**How**:
```bash
# Copy template
cp deploy.conf.example deploy.conf

# Edit with your values
code deploy.conf
```

**Fill in these values**:
```bash
# Get with: az account list --query "[0].id" -o tsv
AZURE_SUBSCRIPTION_ID="12345678-1234-1234-1234-123456789012"

# Get with: az group list --query "[0].name" -o tsv
AZURE_RESOURCE_GROUP="gift-order-rg"

# Get with: az acr list --query "[0].name" -o tsv
AZURE_REGISTRY_NAME="giftorderacr"

# Get with: az webapp list --query "[0].name" -o tsv
AZURE_WEBAPP_NAME="gift-order-app"

# Keep as-is
AZURE_REGISTRY_REPOSITORY="gift-order"
```

**Result**:
- ✅ Configuration file created
- ✅ All required values filled in
- ✅ Ready for deployment

---

### STEP 3: Verify Configuration (1 minute)

**What**: Test that everything is configured correctly BEFORE deploying

**How**:
```bash
./deploy.sh --verify-only
```

**Checks**:
- ✅ Azure CLI installed
- ✅ Docker installed
- ✅ Azure authenticated
- ✅ Azure resources exist
- ✅ Configuration valid

**Result**:
- ✅ Configuration verified
- ✅ Ready to deploy

---

### STEP 4: Run Deployment (5-10 minutes)

**What**: Build Docker image, push to Azure, update app service

**How**:
```bash
./deploy.sh
```

**What it does**:
```
[1/6] Checking prerequisites...          ✅ Done
[2/6] Verifying Azure resources...        ✅ Done
[3/6] Building Docker image...            ⏳ 2-3 min
      → Includes Python, FastAPI, ODBC drivers
[4/6] Pushing to registry...              ⏳ 1-2 min
      → Uploads image to Azure Container Registry
[5/6] Updating App Service...             ✅ Done
      → Configures app to use new image
[6/6] Waiting for startup...              ⏳ 1-2 min
      → Polls /healthz endpoint
      → Waits up to 5 minutes
```

**Result**:
- ✅ Docker image built
- ✅ Image pushed to Azure
- ✅ App Service updated
- ✅ App started (may be initializing)

**Output**:
```
Deployment complete

Subscription:    27320543-d2ea-4fd5-b361-0145cc56934b
ACR:             giftorderacr (giftorderacr.azurecr.io)
Web app:         gift-order-app
Image:           giftorderacr.azurecr.io/gift-order:v1
URL:             https://gift-order-app.azurewebsites.net
```

---

### STEP 5: Configure Database (5 minutes) 🔴 CRITICAL STEP

**What**: Tell the app where the database is and configure other settings

**Why**: The Docker image doesn't include secrets. Azure Portal provides them at runtime.

**How**:

1. Open Azure Portal
2. Navigate to: **App Service** → **gift-order-app** → **Configuration**
3. Click **+ New Application Setting** and add:

| Setting | Value | Get From |
|---------|-------|----------|
| `DATABASE_URL` | `mssql+pyodbc://giftadmin:PASSWORD@server.database.windows.net:1433/giftorders?driver=ODBC+Driver+18+for+SQL+Server&Encrypt=yes&TrustServerCertificate=no` | SQL Database details |
| `APP_ENV` | `production` | Fixed |
| `APP_SECRET_KEY` | (48 random chars) | `python -c "import secrets; print(secrets.token_urlsafe(48))"` |
| `ADMIN_USERNAME` | `admin` | Fixed |
| `ADMIN_PASSWORD_HASH` | (bcrypt hash) | `python scripts/create_admin_hash.py` |
| `ORGANIZER_EMAIL` | your-email@domain.com | Your email |
| `COOKIE_SECURE` | `true` | Fixed |
| `ENABLE_HSTS` | `true` | Fixed |

**Additional Settings** (Optional but recommended):
```
SMTP_HOST = smtp.gmail.com
SMTP_PORT = 587
SMTP_USERNAME = your-email@gmail.com
SMTP_PASSWORD = your-app-password
SMTP_FROM_ADDRESS = no-reply@domain.com
SMTP_USE_TLS = true

BASE_URL = https://gift-order-app.azurewebsites.net
ORG_NAME = Lions Club
LOGO_URL = /static/logo.png
GIFT_OPTIONS = Gift Basket,Coffee Set,Gift Card,Flowers,Custom Gift
```

4. Click **Save** at the top
5. App automatically restarts with new settings

**Result**:
- ✅ Database configured
- ✅ App can access SQL database
- ✅ App has credentials
- ✅ Email (if configured) will send
- ✅ App restarted with new settings

---

### STEP 6: Verify Deployment (2 minutes)

**What**: Test that the deployed app is working correctly

**How**:
```bash
./verify-deployment.sh https://gift-order-app.azurewebsites.net
```

Or let it auto-detect from deploy.conf:
```bash
./verify-deployment.sh
```

**Tests**:
```
[1/8] Health endpoint...                  ✅ Pass
[2/8] Public form loads...                ✅ Pass
[3/8] Landing page...                     ✅ Pass
[4/8] Admin login page...                 ✅ Pass
[5/8] Static files...                     ✅ Pass
[6/8] Security headers...                 ✅ Pass
[7/8] HTTPS enforcement...                ✅ Pass
[8/8] 404 handling...                     ✅ Pass

Result: Deployment verification complete!
```

**Result**:
- ✅ All endpoints responding
- ✅ Security headers present
- ✅ App is healthy

---

### STEP 7: Manual Testing (5 minutes)

**What**: Manually test the actual functionality

**How**:

1. **Visit public form**:
   - Go to: https://gift-order-app.azurewebsites.net/
   - Check page loads and looks correct
   - Check logo/styling loads

2. **Test admin login**:
   - Go to: https://gift-order-app.azurewebsites.net/admin/login
   - Username: `admin`
   - Password: (the password you hashed in ADMIN_PASSWORD_HASH)
   - Login should succeed

3. **Submit test order**:
   - Go to: https://gift-order-app.azurewebsites.net/orders
   - Fill out form completely
   - Submit
   - Should see confirmation page with Order ID

4. **Check email** (if SMTP configured):
   - Check ORGANIZER_EMAIL inbox
   - Should have email with order details
   - If no email: Check logs for SMTP errors

5. **View in admin dashboard**:
   - Login to admin
   - Should see the order you just submitted
   - Try changing status (new → pending → fulfilled)
   - Try exporting to CSV

**Result**:
- ✅ Public form works
- ✅ Admin login works
- ✅ Order submission works
- ✅ Email notifications work (if configured)
- ✅ Admin dashboard functional

---

## Decision Points

### If Verification Fails

```
verify-deployment.sh returns errors
            ↓
    Check logs:
    az webapp log tail --name gift-order-app --resource-group gift-order-rg
            ↓
         Problem identified?
         ↙              ↘
       NO              YES
        ↓               ↓
    Check the          See
    troubleshooting    TROUBLESHOOTING
    section            section in
                      AZURE_DEPLOYMENT_GUIDE.md
```

### If Database Connection Fails

```
App starts but database queries fail
            ↓
    Check DATABASE_URL format in Azure Portal
    Check SQL Server firewall allows App Service IP
    Check SQL Server is running
    Check credentials are correct
            ↓
        Still failing?
            ↓
    SSH into container:
    az webapp create-remote-connection --name gift-order-app
    
    Test connection:
    python -c "from app.database import engine; engine.connect()"
```

### If Admin Login Fails

```
Login attempts always fail
            ↓
    Regenerate password hash:
    python scripts/create_admin_hash.py
            ↓
    Update ADMIN_PASSWORD_HASH in Azure Portal
            ↓
    App restarts
            ↓
    Try login again
```

---

## Rollback Plan

If something goes wrong:

### Quick Restart
```bash
az webapp restart --name gift-order-app --resource-group gift-order-rg
```

### Redeploy Previous Version
```bash
# Edit deploy.conf to use previous IMAGE_TAG
# e.g., change AZURE_IMAGE_TAG="v1" to AZURE_IMAGE_TAG="v0"
./deploy.sh
```

### Rollback Via Deployment Slots
```bash
# If using staging slot, swap back to production
az webapp deployment slot swap \
  --name gift-order-app \
  --resource-group gift-order-rg \
  --slot staging
```

### Full Restoration
```bash
# Delete resource group (WARNING: irreversible)
az group delete --name gift-order-rg --yes --no-wait

# Redeploy from scratch
# Follow the workflow above
```

---

## Common Issues & Quick Fixes

| Issue | Quick Fix |
|-------|-----------|
| "Application Error" | Check: `az webapp log tail ...` |
| DB connection timeout | Add App Service IP to SQL firewall |
| Admin login fails | Run: `python scripts/create_admin_hash.py` then update ADMIN_PASSWORD_HASH |
| No email notifications | Check SMTP settings in Configuration |
| Static files not loading | Verify Docker includes static files |
| Slow performance | Check: App Service Plan SKU (consider B2+) |

---

## Performance Notes

### Typical Timings

| Phase | Time | Notes |
|-------|------|-------|
| Azure resource creation | 5-10 min | One-time, or use Bicep |
| Configuration | 5 min | Copy & edit deploy.conf |
| Verification | 1 min | Pre-flight checks |
| Deployment | 5-10 min | Build + push + restart |
| Database config | 5 min | Portal settings |
| App startup | 1-2 min | startup.sh runs migrations |
| Verification | 2 min | Health checks |
| Manual testing | 5 min | Form submission, etc |
| **Total** | **~30-45 min** | First deployment |

### Subsequent Deployments

After code updates:
```bash
./deploy.sh                    # 5-10 min
./verify-deployment.sh         # 2 min
# Done! ~12 min
```

---

## Monitoring Checklist

After deployment, regularly check:

```bash
# View logs daily
az webapp log tail --name gift-order-app --resource-group gift-order-rg

# Monitor performance
# Portal → Application Insights → Performance

# Check error rates
# Portal → Application Insights → Failures

# Review orders
# Portal → Web App → Visit site → Admin dashboard

# Test health
curl https://gift-order-app.azurewebsites.net/healthz
```

---

## Next Steps After Successful Deployment

1. ✅ Send test orders through public form
2. ✅ Verify email notifications are received
3. ✅ Test admin dashboard functionality
4. ✅ Configure custom domain (if needed)
5. ✅ Set up monitoring and alerts
6. ✅ Plan backup strategy
7. ✅ Document for team
8. ✅ Schedule regular testing

---

**Ready to deploy?** Start with Step 1! 🚀

For detailed help on any step, see **AZURE_DEPLOYMENT_GUIDE.md**
