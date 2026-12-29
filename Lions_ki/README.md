# Gift Order App

Secure, Azure-ready gift order web application built with FastAPI, SQLAlchemy 2.x,
Jinja2, and Alembic.

> **Read [`initial_prompt.md`](./initial_prompt.md) first** for the full design
> brief. The current build was generated from that document.

## What it does

- Public, mobile-friendly gift order form (with consent and a short privacy notice)
- Email notification to the organizer for every new order (SMTP)
- Authenticated admin dashboard: list orders, change status, export CSV
- Server-rendered admin reports view (KPIs and 14-day activity)
- CSRF protection, rate limiting, secure session cookies, OWASP security headers
- SQLite for local dev, Azure SQL Database for production
- One-click local launcher (`./start.sh`) and `docker-compose up --build`
- GitHub Actions CI: ruff, pytest, bandit, pip-audit
- Azure Bicep template under `infrastructure/main.bicep`

## Why FastAPI (not Streamlit)

Streamlit is great for prototypes but does not give us proper routing, CSRF,
form validation, secure session cookies, rate limiting, or middleware-style
security headers - all required for a public site that handles personal data.
FastAPI gives us all of that with first-class type-checked code. The admin
reporting view is therefore implemented as a normal FastAPI route
(`/admin/reports`), not a separate Streamlit app.

## Why Azure App Service (not a VM)

App Service provides managed TLS, easy HTTPS-only enforcement, deployment
slots, scaling, App Settings, and Key Vault references, with no OS to patch.
The Bicep template provisions an App Service Plan + Linux App Service +
system-assigned Managed Identity + Key Vault.

## Why Azure SQL (not SQLite) in production

SQLite is great for local dev and tiny prototypes, but in App Service it does
not survive instance recycles cleanly, scales poorly, and breaks when you
enable deployment slots or multiple instances. Azure SQL gives you backups,
point-in-time restore, and a managed identity story.

## Architecture

```mermaid
flowchart LR
    user[Member browser] -->|HTTPS| app[FastAPI on Azure App Service]
    admin[Organizer browser] -->|HTTPS, session cookie| app
    app -->|SQLAlchemy 2.x| db[(Azure SQL Database)]
    app -->|SMTP TLS| smtp[(SMTP provider)]
    app -. Managed Identity .-> kv[(Azure Key Vault)]
    app -. optional .-> ai[(Application Insights)]
```

## Tech stack

| Area              | Choice                                |
| ----------------- | ------------------------------------- |
| Language          | Python 3.12+                          |
| Backend           | FastAPI                               |
| Templates         | Jinja2 (autoescape on)                |
| Frontend          | Local CSS (no CDN)                    |
| ORM               | SQLAlchemy 2.x                        |
| Migrations        | Alembic                               |
| Validation        | Pydantic v2                           |
| Local DB          | SQLite                                |
| Production DB     | Azure SQL Database                    |
| Email             | SMTP over TLS                         |
| Auth              | Session-based admin (bcrypt)          |
| Rate limiting     | slowapi                               |
| Local server      | uvicorn                               |
| Production server | gunicorn + uvicorn worker             |
| Container         | Docker (non-root, healthcheck)        |
| CI                | GitHub Actions                        |
| Scanning          | ruff, bandit, pip-audit               |

## Quick start (one click)

```bash
./start.sh
```

That script:

1. Cleans Python and tool caches (and the venv's pip cache)
2. Creates `./venv` if missing and installs `requirements.txt`
3. Copies `.env.example` to `.env` if you don't have one
4. Frees the target port (kills any leftover process on it)
5. Runs `alembic upgrade head`
6. Starts FastAPI via uvicorn on `http://localhost:8000`

Open <http://localhost:8000> for the public form,
<http://localhost:8000/admin/login> for the admin.

Stop everything with:

```bash
./start.sh --stop
```

Use a different port:

```bash
APP_PORT=9000 ./start.sh
```

## Manual setup (without start.sh)

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# (edit .env)

alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

## Docker / docker-compose

```bash
docker compose up --build
```

The app is then available at <http://localhost:8000>. The SQLite database is
stored in a named Docker volume (`gift_data`) so it survives container
restarts. Migrations run automatically on container start.

## Environment variables

| Variable                | Purpose                                     | Default                                |
| ----------------------- | ------------------------------------------- | -------------------------------------- |
| `APP_NAME`              | Display name in the title bar               | `Gift Order App`                       |
| `APP_ENV`               | `development`, `test`, `production`         | `development`                          |
| `APP_SECRET_KEY`        | Session signing (min 32 chars)              | _required in prod_                     |
| `BASE_URL`              | Public URL for emails                       | `http://localhost:8000`                |
| `ORG_NAME`              | Shown in header / templates                 | `My Organization`                      |
| `LOGO_URL`              | Path to logo                                | `/static/logo.png`                     |
| `GIFT_OPTIONS`          | Comma-separated list                        | five sample gifts                      |
| `DATABASE_URL`          | SQLAlchemy URL                              | `sqlite:///./gift_orders.db`           |
| `ADMIN_USERNAME`        | Admin login                                 | `admin`                                |
| `ADMIN_PASSWORD_HASH`   | bcrypt hash of admin password               | _required_                             |
| `ADMIN_SESSION_MINUTES` | Admin session lifetime                      | `60`                                   |
| `ORGANIZER_EMAIL`       | Where order notifications go                | `organizer@example.com`                |
| `EMAIL_PROVIDER`        | Currently only `smtp`                       | `smtp`                                 |
| `SMTP_HOST`             | SMTP host                                   | _empty (skips email locally)_          |
| `SMTP_PORT`             | SMTP port                                   | `587`                                  |
| `SMTP_USERNAME`         | SMTP user                                   | _empty_                                |
| `SMTP_PASSWORD`         | SMTP password                               | _empty_                                |
| `SMTP_FROM_ADDRESS`     | "From" header                               | `no-reply@example.com`                 |
| `SMTP_USE_TLS`          | STARTTLS                                    | `true`                                 |
| `COOKIE_SECURE`         | `true` only behind HTTPS                    | `false`                                |
| `RATE_LIMIT_ORDER`      | Public form rate limit                      | `5/minute`                             |
| `RATE_LIMIT_ADMIN`      | Admin login rate limit                      | `5/minute`                             |
| `ENABLE_HSTS`           | Adds `Strict-Transport-Security`            | `false` (auto-on in production)        |
| `AZURE_KEY_VAULT_URL`   | Optional, future Key Vault integration      | _empty_                                |

## Database setup / migrations

```bash
# create or upgrade schema
alembic upgrade head

# create a new migration after editing models.py
alembic revision --autogenerate -m "describe change"
```

## Email setup

Set all `SMTP_*` variables and `ORGANIZER_EMAIL`. If `SMTP_HOST` is empty,
the app simply logs `email_notification_status=not_configured` and skips
sending - so order submission still works during local development.

For Gmail, use an App Password, not your account password.

## Admin password hash generation

```bash
make hash-pw
# or:
python scripts/create_admin_hash.py
```

Paste the printed hash into `ADMIN_PASSWORD_HASH` in your `.env`
(or App Service Configuration in production).

## Running tests

```bash
make test
```

Or run a focused subset:

```bash
pytest tests/test_admin_auth.py -q
```

## Lint / security scanning

```bash
make lint            # ruff
make security-scan   # bandit + pip-audit
```

## Azure App Service deployment

```bash
# 1. Resource group + plan + web app
az group create --name gift-order-rg --location westeurope

az appservice plan create \
  --name gift-order-plan \
  --resource-group gift-order-rg \
  --sku B1 \
  --is-linux

az webapp create \
  --name gift-order-app \
  --resource-group gift-order-rg \
  --plan gift-order-plan \
  --runtime "PYTHON:3.12"

az webapp update \
  --name gift-order-app \
  --resource-group gift-order-rg \
  --https-only true

# 2. Configure App Settings (or use Key Vault references)
az webapp config appsettings set \
  --name gift-order-app \
  --resource-group gift-order-rg \
  --settings \
    APP_ENV=production \
    APP_SECRET_KEY="$(python -c 'import secrets;print(secrets.token_urlsafe(48))')" \
    ADMIN_USERNAME=admin \
    ADMIN_PASSWORD_HASH='<paste-bcrypt-hash>' \
    ORGANIZER_EMAIL=organizer@example.com \
    COOKIE_SECURE=true \
    ENABLE_HSTS=true

# 3. Set the startup command
az webapp config set \
  --name gift-order-app \
  --resource-group gift-order-rg \
  --startup-file "bash startup.sh"

# 4. Deploy code
az webapp deploy \
  --name gift-order-app \
  --resource-group gift-order-rg \
  --src-path . \
  --type zip
```

> App Service names are **globally unique** - pick something else if
> `gift-order-app` is taken.

### Bicep alternative

```bash
az deployment group create \
  --resource-group gift-order-rg \
  --template-file infrastructure/main.bicep \
  --parameters appName=gift-order-app
```

### View logs

```bash
az webapp log tail --name gift-order-app --resource-group gift-order-rg
```

### Custom domain + managed TLS

```bash
az webapp config hostname add \
  --webapp-name gift-order-app \
  --resource-group gift-order-rg \
  --hostname gifts.example.org

az webapp config ssl create \
  --resource-group gift-order-rg \
  --name gift-order-app \
  --hostname gifts.example.org

az webapp config ssl bind \
  --resource-group gift-order-rg \
  --name gift-order-app \
  --certificate-thumbprint <thumbprint> \
  --ssl-type SNI
```

### Azure SQL for production

1. Create the server + database (see `infrastructure/main.bicep`, `deploySql=true`).
2. Set `DATABASE_URL` in App Settings, e.g.:
   ```
   mssql+pyodbc://user:pass@server.database.windows.net:1433/giftorders?driver=ODBC+Driver+18+for+SQL+Server&Encrypt=yes
   ```
3. Uncomment `pyodbc==5.2.0` in `requirements.txt` and redeploy.
4. Open the firewall for App Service outbound IPs or use a private endpoint.

### Key Vault + Managed Identity

Store any secret as a Key Vault secret, then reference it from App Settings:

```
@Microsoft.KeyVault(SecretUri=https://<vault>.vault.azure.net/secrets/APP_SECRET_KEY/)
```

The Bicep template grants the App Service's identity the
`Key Vault Secrets User` role automatically.

### Application Insights (optional)

Set `deployAppInsights=true` in the Bicep deployment, then add
`APPLICATIONINSIGHTS_CONNECTION_STRING` to App Settings.

## Security checklist

- [x] CSRF token on every form
- [x] bcrypt-hashed admin password (no plaintext)
- [x] Constant-time username/password comparison
- [x] Per-route rate limiting (public + admin)
- [x] Honeypot field
- [x] Server-side validation (Pydantic v2 + gift list whitelist)
- [x] SQLAlchemy ORM only (no string-built SQL)
- [x] Jinja2 autoescape on
- [x] Strict CSP (no remote scripts/styles)
- [x] `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`,
      `Referrer-Policy`, `Permissions-Policy`
- [x] HSTS in production
- [x] HttpOnly + SameSite=Lax session cookies; Secure in production
- [x] No PII in logs
- [x] No secrets in code; `.env` ignored
- [x] CI: ruff + pytest + bandit + pip-audit

## Privacy and data handling

- Members must tick a consent checkbox before submitting.
- Order details are visible only to the authenticated admin.
- Logs contain no PII (only order ID / gift / status transitions).
- IPs are stored as a salted SHA-256 hash, never raw, only used to detect
  abuse.

### Export order data

Authenticated admins can download all orders:

```
GET /admin/orders.csv
```

### Delete order data

Manual deletion (for now) by an operator with DB access:

```sql
DELETE FROM orders WHERE id = :id;
```

A future enhancement is a UI-driven "delete" / "anonymize" action.

## Troubleshooting

- **"Invalid CSRF token"** - your session cookie expired or you reused a stale
  form. Reload the page and try again.
- **Login always fails** - regenerate `ADMIN_PASSWORD_HASH` with
  `make hash-pw` and make sure the `.env` line is exactly the printed string
  (no quotes).
- **No emails** - check that `SMTP_HOST` is set; the app logs
  `email_notification_status=not_configured` if SMTP is missing.
- **Port already in use** - `./start.sh` frees the port automatically; if
  not, run `./start.sh --stop` first.

## Future enhancements

- Microsoft Entra ID admin login (multi-operator)
- Azure Key Vault secret references (built-in)
- Application Insights monitoring + alerts
- Azure Front Door + WAF
- Cloudflare Turnstile / CAPTCHA on the public form
- Email confirmation to the member (with order ID)
- Email on status change to the member
- Excel export and admin search/filter
- Audit log table
- Automated SQL backup retention
- Automated data retention / anonymization job
- Azure AD B2C for external member auth
- Optional Azure OpenAI summary of new orders for the admin

## Assumptions made

- Fewer than ~1000 orders/month.
- One admin account in v1.
- SMTP is the email transport.
- Logo lives at `app/static/logo.png` (already populated with the provided
  `lions_logo_3.png`).
- Custom domain is optional; HTTPS-only is mandatory in production.
- SQLite is fine locally; Azure SQL is recommended in production.
