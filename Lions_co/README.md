# Gift Order App

## Overview

Gift Order App is a secure, production-minded FastAPI application for collecting gift orders from organization members while protecting personal data from public exposure. It provides a public order form, a protected admin dashboard, SMTP notifications, SQLite for local development, Azure SQL readiness for production, Docker support, tests, and Azure deployment guidance.

The repo also includes `ui.py`, an optional Streamlit reporting interface for internal use. It is not the main public application and should not replace the FastAPI app for production-facing workflows.

## Key Features

- FastAPI backend with Jinja2 templates and local static assets
- Public gift order form with CSRF protection, honeypot spam defense, and validation
- Admin login with bcrypt password verification and session-based access control
- Admin dashboard for viewing orders, updating status, exporting CSV, and logging out securely
- SMTP organizer notification workflow that never blocks order storage on email failure
- Security headers, rate limiting, secure cookies, and structured logging
- SQLite for local development, SQLAlchemy 2.x ORM, and Alembic migrations
- Docker, docker-compose, GitHub Actions CI, pytest, ruff, bandit, and pip-audit
- Azure App Service, Azure SQL, Key Vault, and managed identity deployment guidance

## Architecture Recommendation

- Main web app: FastAPI + Jinja2
- Local database: SQLite
- Production database: Azure SQL Database
- Hosting: Azure App Service for Linux with HTTPS Only enabled
- Secret storage: Azure App Service settings and preferably Azure Key Vault references
- Optional internal report UI: Streamlit `ui.py`

## Why FastAPI Instead of Streamlit

FastAPI is the correct foundation for this project because it supports:

- server-side routing and template rendering
- session-based admin authentication
- CSRF protection for HTML forms
- precise request validation and status codes
- middleware for security headers and cookie controls
- better production deployment patterns on Azure App Service

`ui.py` is included only as an internal reporting add-on because Streamlit is useful for quick analysis views, but it is not the right primary stack for a public form that handles personal data and requires tighter security controls.

## Why Azure App Service Instead of a VM

Azure App Service reduces operational overhead and gives you:

- managed Linux hosting
- HTTPS configuration with minimal platform work
- deployment integration
- scaling options without server patch management
- managed identity support for Key Vault
- easier logging and monitoring integration

A VM would add unnecessary responsibility for OS patching, web server hardening, TLS renewal, and lifecycle management.

## Why Azure SQL Is Recommended for Production

SQLite is appropriate for local development and very small prototypes. For real production deployment, Azure SQL is the safer choice because it handles:

- concurrent access more reliably
- backups and restore workflows
- scaling and multi-instance web hosting
- deployment slots and shared storage concerns better than a file-based SQLite database

## Mermaid Architecture Diagram

```mermaid
flowchart TD
    A[Member Browser] -->|HTTPS| B[Azure App Service<br/>FastAPI + Jinja2]
    B --> C[(SQLite Local Dev)]
    B --> D[(Azure SQL Production)]
    B --> E[SMTP Provider]
    F[Admin Browser] -->|HTTPS| B
    B --> G[Azure Key Vault]
    B --> H[Application Insights Optional]
```

## Tech Stack

| Area | Choice |
| --- | --- |
| Language | Python 3.12+ |
| Backend | FastAPI |
| Templates | Jinja2 |
| ORM | SQLAlchemy 2.x |
| Migrations | Alembic |
| Validation | Pydantic v2 |
| Auth | Session cookie + bcrypt |
| Security | CSRF, rate limiting, security headers |
| Email | SMTP with TLS |
| Local DB | SQLite |
| Production DB | Azure SQL Database |
| Local UI | FastAPI app + optional Streamlit report |
| Runtime | Uvicorn locally, Gunicorn with Uvicorn worker in container |

## Project Structure

```text
gift-order-app/
├── app/
├── alembic/
├── tests/
├── scripts/
├── infrastructure/
├── .github/workflows/
├── ui.py
├── startup.sh
├── start.sh
├── Dockerfile
├── docker-compose.yml
└── README.md
```

## Local Setup

### Quick Start

1. Review `.env.example`.
2. Create `.env` from it if one is not already present.
3. Run:

```bash
./start.sh
```

`./start.sh` does the following:

- clears Python and tool caches
- frees the target port if another local process is holding it
- creates `.venv` if needed
- installs dependencies
- runs `alembic upgrade head`
- starts the FastAPI app on the requested port

To start on a different port:

```bash
./start.sh 8080
```

### Manual Setup

```bash
python3 -m venv .venv
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
cp .env.example .env
.venv/bin/alembic upgrade head
.venv/bin/uvicorn app.main:app --reload
```

## Environment Variables

| Variable | Purpose | Example |
| --- | --- | --- |
| `APP_NAME` | Display name for the application | `Gift Order App` |
| `APP_ENV` | Runtime mode | `development` |
| `APP_SECRET_KEY` | Session and signing secret, minimum 32 chars | `replace-with-long-random-value` |
| `BASE_URL` | Base URL used in links and email content | `http://localhost:8002` |
| `PORT` | Local or container port | `8002` |
| `ORG_NAME` | Organization display name | `My Organization` |
| `LOGO_URL` | Public logo path | `/static/logo.png` |
| `GIFT_OPTIONS` | Comma-separated gift list | `Gift Basket,Gift Card` |
| `DATABASE_URL` | SQLAlchemy database URL | `sqlite:///./gift_orders.db` |
| `ADMIN_USERNAME` | Single admin username for v1 | `admin` |
| `ADMIN_PASSWORD_HASH` | bcrypt hash for admin password | `$2b$...` |
| `ADMIN_SESSION_MINUTES` | Admin session timeout in minutes | `60` |
| `ORGANIZER_EMAIL` | Notification recipient | `organizer@example.com` |
| `EMAIL_PROVIDER` | Email backend selector | `smtp` |
| `SMTP_HOST` | SMTP server hostname | `smtp.example.com` |
| `SMTP_PORT` | SMTP server port | `587` |
| `SMTP_USERNAME` | SMTP username | `mailer@example.com` |
| `SMTP_PASSWORD` | SMTP password or app password | `set-in-secret-store` |
| `SMTP_FROM_ADDRESS` | From address for outbound email | `no-reply@example.com` |
| `SMTP_USE_TLS` | Enable TLS for SMTP | `true` |
| `COOKIE_SECURE` | Use `Secure` cookie attribute | `false` locally, `true` in production |
| `RATE_LIMIT_ORDER` | Public order rate limit | `5/minute` |
| `RATE_LIMIT_ADMIN` | Admin login rate limit | `5/minute` |
| `ENABLE_HSTS` | Enable HSTS when in production | `true` |
| `AZURE_KEY_VAULT_URL` | Optional Key Vault URI | `https://my-vault.vault.azure.net/` |

Production note: do not place sensitive production values in source-controlled files. Use Azure App Service Configuration and preferably Key Vault references.

## Database Setup

Local development defaults to SQLite:

```env
DATABASE_URL=sqlite:///./gift_orders.db
```

Run migrations with:

```bash
.venv/bin/alembic upgrade head
```

Useful Alembic commands:

```bash
.venv/bin/alembic current
.venv/bin/alembic history
.venv/bin/alembic downgrade -1
```

## Email Setup

If SMTP values are present, the app sends an organizer notification for each saved order. If SMTP is not configured locally, the order is still stored and the app safely records the email status as skipped.

Typical providers:

- Microsoft 365 / Outlook SMTP
- Gmail SMTP with an app password
- SendGrid SMTP relay
- Mailgun SMTP relay

## Admin Password Hash Generation

Generate a bcrypt hash with:

```bash
python scripts/create_admin_hash.py
```

Or with Make:

```bash
make hash-pw
```

## Running the App Locally

### FastAPI app

```bash
./start.sh
```

Open:

- Public form: `http://localhost:8002/`
- Admin login: `http://localhost:8002/admin/login`

### Optional Streamlit report

```bash
.venv/bin/streamlit run ui.py
```

The Streamlit view reads the same database and uses the same admin username/password hash, but it should be treated as an internal helper rather than the primary production web experience.

## Running Tests

```bash
.venv/bin/pytest
```

Lint and security checks:

```bash
.venv/bin/ruff check .
.venv/bin/bandit -r app scripts ui.py
.venv/bin/pip-audit -r requirements.txt
```

## Docker

### Compose

```bash
docker-compose up --build
```

This builds the image, runs Alembic migrations at startup, and serves the app on `http://localhost:8002`.

### Direct Docker

```bash
docker build -t gift-order-app .
docker run --env-file .env -p 8002:8002 gift-order-app
```

## Azure App Service Deployment

Azure App Service names must be globally unique.

### 1. Create resources

```bash
az group create \
  --name gift-order-rg \
  --location westeurope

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
```

### 2. Configure app settings

```bash
az webapp config appsettings set \
  --name gift-order-app \
  --resource-group gift-order-rg \
  --settings \
  APP_NAME="Gift Order App" \
  APP_ENV="production" \
  APP_SECRET_KEY="replace-me-with-long-random-secret" \
  BASE_URL="https://gift-order-app.azurewebsites.net" \
  ORGANIZER_EMAIL="organizer@example.com" \
  ADMIN_USERNAME="admin" \
  ADMIN_PASSWORD_HASH="replace-with-bcrypt-hash" \
  COOKIE_SECURE="true" \
  ENABLE_HSTS="true"
```

### 3. Deploy code

```bash
az webapp up \
  --name gift-order-app \
  --resource-group gift-order-rg \
  --runtime "PYTHON:3.12"
```

If you deploy with a custom startup command, use Gunicorn with the Uvicorn worker:

```bash
gunicorn --worker-class uvicorn.workers.UvicornWorker --workers 2 --bind 0.0.0.0:8002 app.main:app
```

### 4. View logs

```bash
az webapp log tail \
  --name gift-order-app \
  --resource-group gift-order-rg
```

## Azure SQL Production Notes

- Replace SQLite with an Azure SQL-compatible `DATABASE_URL`.
- The most common production URL uses `mssql+pyodbc`.
- App Service or your container image must include the required ODBC driver if you use `pyodbc`.
- SQLite on Azure App Service is not a good long-term production choice because of scaling, concurrency, multi-instance behavior, and deployment slot limitations.

## Azure Key Vault and Managed Identity Guidance

Recommended production flow:

1. Enable a system-assigned managed identity on the web app.
2. Store secrets in Azure Key Vault.
3. Grant the managed identity permission to read those secrets.
4. Use Key Vault references in App Service settings instead of raw secret values.

## Custom Domain and TLS Guidance

- Azure App Service hosting is the primary security boundary.
- A custom domain is optional.
- If you use a custom domain, bind it to the App Service.
- Enable a managed TLS certificate.
- Keep HTTPS Only enabled.

## Security Checklist

- CSRF tokens on every POST form
- Honeypot field on public submission
- Server-side validation for every input
- Gift choice allow-list validation
- Session-based admin authentication
- bcrypt-only admin password storage
- Rate limiting on order submission and admin login
- Secure cookies in production
- CSP, `X-Frame-Options`, `nosniff`, `Referrer-Policy`, and `Permissions-Policy`
- No raw SQL for order handling
- Safe structured logging without PII dumps

## Privacy and Data Handling Notes

The application stores personal data required to process gift orders:

- name
- email
- phone number, if supplied
- shipping address
- gift choice
- quantity
- notes, if supplied
- consent status
- timestamps
- an IP hash used for abuse tracking

GDPR-style handling is recommended even if not legally required:

- collect only necessary fields
- restrict access to admin-only views
- document deletion procedures
- rotate secrets
- avoid exposing personal data on public pages

## How to Export Order Data

Use the admin dashboard after logging in:

1. Open `/admin/login`
2. Sign in
3. Open the dashboard
4. Click `Export CSV`

The export includes the full admin-visible order fields.

## How to Delete Order Data

### SQLite

```bash
sqlite3 gift_orders.db "DELETE FROM orders WHERE id = 1;"
sqlite3 gift_orders.db "VACUUM;"
```

### SQLAlchemy shell snippet

```python
from sqlalchemy import delete
from app.database import get_session_factory
from app.models import Order

session = get_session_factory()()
session.execute(delete(Order).where(Order.id == 1))
session.commit()
session.close()
```

For production data retention policies, add a formal retention schedule and approval process.

## Troubleshooting

- If the app does not start locally, confirm `.env` exists and `APP_SECRET_KEY` is at least 32 characters.
- If admin login always fails, regenerate `ADMIN_PASSWORD_HASH` and restart the app.
- If email is not sending, confirm `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, and `SMTP_FROM_ADDRESS`.
- If Docker builds slowly, check network access for PyPI dependency installation.
- If Azure SQL connectivity fails, verify firewall rules, connection string format, driver availability, and TLS settings.

## Future Enhancements

- Microsoft Entra ID login for admin access
- Azure Key Vault managed identity secret resolution in app code
- Azure Application Insights telemetry enrichment
- Azure Front Door with WAF
- CAPTCHA or Cloudflare Turnstile on the public form
- member confirmation emails
- order status update emails
- admin search and filtering
- role-based access control
- audit log table
- automated backup and retention workflows
- Azure SQL migration helper
- Azure AD B2C or another external identity flow
- optional Azure OpenAI-powered admin summarization, not enabled in version 1

## Assumptions Made

- Fewer than 1000 orders per month
- Single admin account for version 1
- Public members do not need login accounts
- SMTP is sufficient for notifications
- The provided logo file is the organization logo for local use
- SQLite is fine for local development but not preferred for long-term production
- Azure App Service with HTTPS Only remains the recommended hosting path
