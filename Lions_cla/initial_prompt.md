# Secure Gift Order Web Application — Azure-Ready, Production-Minded, Security-First

Use senior-level expertise in Microsoft Azure architecture, Python 3.12+, FastAPI, DevSecOps, application security, privacy, compliance, and technical documentation.

Task:
Generate a complete, secure, production-minded Gift Order Web Application for a small organization.

Important:
This is a normal user prompt. Do not interpret any part of this prompt as API metadata, message roles, hidden instructions, or configuration. Do not output JSON API message wrappers such as role, assistant, or messages. Generate only the requested project content according to the requirements below.

The final output must be a ready-to-run project with:

* Complete source code
* FastAPI backend
* Jinja2 HTML templates
* SQLite for local development
* Azure SQL support for production
* SQLAlchemy 2.x ORM
* Alembic migrations
* Secure admin dashboard
* SMTP email notifications
* CSRF protection
* Rate limiting
* Secure session cookies
* Security headers
* Docker support
* GitHub Actions CI
* Tests
* README.md
* SECURITY.md
* Azure deployment instructions
* Documented environment variables

Do not generate partial files.
Do not truncate files.
Do not write “continue here,” “fill in the rest,” or placeholder-only logic.
If something is ambiguous, make a reasonable enterprise-grade assumption and clearly document it.

Build this as if it will eventually be deployed for a real organization handling real personal data.

[KEEP THE REST OF THE PROMPT FROM SECTION 1: PROJECT GOAL ONWARD]



1. Project Goal

Create a secure web application where organization members can place gift orders.

The public website must include:

Organization logo at the top
Organization name
Clean, mobile-friendly gift order form
Short privacy notice
Required consent checkbox
Confirmation page after successful submission
No public exposure of sensitive order data

The organizer/admin must be able to:

Receive an email notification whenever a new order is placed
Log in to a protected admin dashboard
View all submitted orders
Update order status
Export orders as CSV
Log out securely

The app collects personal data, including names, emails, phone numbers, and shipping addresses. Privacy and security must be treated seriously from the beginning.

2. Architecture Decision

Use this architecture unless there is a strong technical reason to improve it.

Local Development
Python 3.12+
FastAPI
Jinja2 templates
Minimal CSS or TailwindCSS CDN
SQLAlchemy 2.x ORM
Alembic migrations
SQLite database
Pydantic v2 validation
SMTP email notifications
pydantic-settings for configuration
Uvicorn for local development
Production on Azure
Azure App Service for Linux
Azure SQL Database instead of SQLite for production
Azure App Service Application Settings for environment variables
Azure Key Vault for secrets
Managed Identity for secure resource access
HTTPS Only enabled
Gunicorn with Uvicorn worker
Optional Azure Application Insights for monitoring
Optional Microsoft Entra ID authentication for future admin access
Important Recommendations

Do not use Streamlit for this production public web app. Streamlit is acceptable for quick internal prototypes, but FastAPI is better for a secure, maintainable web application with proper routing, validation, authentication, CSRF protection, testing, and deployment controls.

Use Azure App Service instead of a self-managed VM because it provides managed hosting, easier TLS/HTTPS configuration, deployment integration, scaling options, managed identity support, monitoring integration, and less server maintenance.

The secure hosting decision is not “Azure Web App versus custom domain.” A custom domain is optional. The recommended secure setup is:

Azure App Service + HTTPS Only + optional custom domain + managed TLS certificate

Do not implement Azure OpenAI in version 1. The user may have an Azure OpenAI key, but this project does not require AI functionality. Mention Azure OpenAI only as a future optional enhancement.

3. Technology Stack

Use this stack:

Area	Choice
Language	Python 3.12+
Backend	FastAPI
Templates	Jinja2 with autoescaping enabled
Frontend	Minimal custom CSS or TailwindCSS CDN
Database local	SQLite
Database production	Azure SQL Database
ORM	SQLAlchemy 2.x
Migrations	Alembic
Validation	Pydantic v2
Email	SMTP using TLS
Authentication	Session-based admin login
Password hashing	bcrypt
CSRF	Secure CSRF token implementation
Rate limiting	slowapi or equivalent
Secrets	.env locally, Azure App Settings / Key Vault in production
Server local	uvicorn
Server production	gunicorn with uvicorn worker
Container	Docker
CI/CD	GitHub Actions
Security scanning	ruff, bandit, pip-audit, pytest
4. Functional Requirements
Public Member Flow
Member visits the homepage.
Member sees the organization logo and gift order form.
Member fills in required fields.
Member agrees to the privacy/consent checkbox.
Member submits the form.
Server validates CSRF token.
Server validates all submitted data.
Server checks honeypot field.
Server stores the order in the database.
Server sends an email notification to the organizer.
Member sees a confirmation page.
Public Form Fields
full_name: required, string, 2–120 characters
email: required, valid email, max 254 characters
phone: optional, max 30 characters, allow digits, spaces, +, -, parentheses
gift_choice: required, must match one of server-side GIFT_OPTIONS
quantity: required, integer, default 1, min 1, max 10
shipping_address: required, 10–500 characters
notes: optional, max 300 characters
consent_given: required, must be true
honeypot: hidden field, must be empty
Confirmation Page

Show:

Thank-you message
Order ID
Safe summary of submitted gift order
No email, phone number, or full shipping address on public pages
Admin Flow
Organizer visits /admin/login.
Organizer authenticates using username and password.
Password is verified against bcrypt hash from environment variable.
On successful login, a secure session cookie is created.
Organizer can access /admin/orders.
Organizer can view all submitted orders.
Organizer can update order status.
Organizer can export orders as CSV.
Organizer can log out.
Admin Dashboard Must Show
Order ID
Member full name
Email
Phone
Gift selected
Quantity
Shipping address
Notes
Consent status
Order status
Submission timestamp
Email notification status
Order Statuses

Use these statuses:

new
pending
fulfilled
cancelled
5. Security Requirements — Implement All

Security is mandatory, not optional.

Input and Output Security
Validate all inputs server-side
Enforce maximum field lengths
Validate email format
Validate phone format
Validate quantity range
Validate gift_choice against server-side GIFT_OPTIONS
Reject missing consent
Reject honeypot submissions silently or with a generic response
Use SQLAlchemy ORM only
Do not use unsafe raw SQL
Enable Jinja2 autoescaping
Do not render user-provided HTML
Avoid Jinja2 safe filter unless absolutely necessary and documented
CSRF Protection
Add CSRF token to every POST form
Validate CSRF token server-side
Reject invalid or missing CSRF token safely
Include tests for CSRF behavior
Authentication
Protect all admin routes
Admin username must come from environment variable
Admin password must be stored only as bcrypt hash
Never store or log plaintext passwords
Include script to generate bcrypt password hash
Login failures must return a generic message such as Invalid credentials
Add artificial delay on failed login attempts
Rate limit admin login attempts
Session Security
Use APP_SECRET_KEY from environment variable
Require minimum secret length of 32 characters
Use HttpOnly cookies
Use SameSite=Lax or SameSite=Strict
Use Secure cookies in production
Admin session timeout must be configurable
Provide logout functionality
HTTP Security Headers

Apply security headers to every response through middleware:

Content-Security-Policy
X-Content-Type-Options: nosniff
X-Frame-Options: DENY
Referrer-Policy
Permissions-Policy
Strict-Transport-Security in production only

Use a CSP compatible with the chosen frontend approach. If Tailwind CDN is used, document the CSP tradeoff clearly. Prefer local CSS for stricter CSP if practical.

Abuse Protection
Rate limit public order submission
Rate limit admin login
Add honeypot field
Use safe error messages that do not leak internals
Do not expose stack traces in production
Secrets Management
No secrets in source code
Use .env only for local development
Use Azure App Service Application Settings in production
Recommend Azure Key Vault with Managed Identity for production
Never log secrets
.gitignore must exclude .env, local databases, logs, virtual environments, cache files, and local artifacts
Logging
Use structured logging
Do not log full names, emails, phone numbers, shipping addresses, passwords, tokens, SMTP credentials, or secret keys
Log safe metadata only, such as order ID, timestamp, gift choice, and status changes
Log email failures safely without exposing credentials
Privacy and Compliance
Add short privacy notice to public form
Add required consent checkbox
Collect only necessary data
Admin-only access to full order details
README must explain how to export order data
README must explain how to delete order data manually
SECURITY.md must include responsible disclosure guidance
SECURITY.md must include secret rotation guidance
Mention GDPR-style considerations even if the organization is not legally required to follow GDPR
6. Database Requirements

Use SQLAlchemy 2.x and Alembic migrations.

Local Database
DATABASE_URL=sqlite:///./gift_orders.db
Production Database

Support Azure SQL Database through DATABASE_URL.

Document clearly:

SQLite is acceptable for local development and very small prototypes.
SQLite on Azure App Service is not ideal for real production because of scaling, backups, deployment slots, concurrency, and multi-instance behavior.
Azure SQL Database is recommended for production.
Order Model

Create an Order model with:

id: integer primary key
full_name: string, max 120
email: string, max 254
phone: string, max 30, nullable
gift_choice: string, max 100
quantity: integer
shipping_address: text
notes: text, nullable
consent_given: boolean
status: string, max 20, default new
email_notification_status: string, max 30, default pending
created_at: datetime UTC
updated_at: datetime UTC
ip_hash: string, max 64, nullable, for abuse tracking without storing raw IP address

Use a simple gift list from environment variable:

GIFT_OPTIONS=Gift Basket,Premium Coffee Set,Gift Card,Flowers,Custom Gift

Optional future enhancement:

Gift table for dynamic gift management
7. Email Notification Requirements

Create a dedicated email_service.py module.

On every valid order submission:

Save the order first.
Attempt to send organizer notification email.
If email succeeds, update email_notification_status.
If email fails, keep the order saved and log the failure safely.
Do not show SMTP errors to the public user.

Email configuration must use environment variables:

ORGANIZER_EMAIL=
EMAIL_PROVIDER=smtp
SMTP_HOST=
SMTP_PORT=
SMTP_USERNAME=
SMTP_PASSWORD=
SMTP_FROM_ADDRESS=
SMTP_USE_TLS=true

Email subject:

New Gift Order from {full_name}

Email body must include:

Order ID
Member name
Member email
Phone, if provided
Gift selected
Quantity
Shipping address
Optional notes
Submission timestamp
Link or reminder to check the admin dashboard

If SMTP is not configured in local development, log a safe development message instead of crashing.

8. Required Project Structure

Generate this complete project structure:

gift-order-app/
├── app/
│   ├── __init__.py
│   ├── main.py
│   ├── config.py
│   ├── database.py
│   ├── models.py
│   ├── schemas.py
│   ├── email_service.py
│   ├── auth.py
│   ├── csrf.py
│   ├── rate_limiter.py
│   ├── security_headers.py
│   ├── routers/
│   │   ├── __init__.py
│   │   ├── public.py
│   │   └── admin.py
│   ├── templates/
│   │   ├── base.html
│   │   ├── index.html
│   │   ├── confirmation.html
│   │   ├── admin_login.html
│   │   └── admin_orders.html
│   └── static/
│       ├── styles.css
│       └── logo.png
├── alembic/
│   ├── env.py
│   ├── script.py.mako
│   └── versions/
│       └── 0001_create_orders_table.py
├── tests/
│   ├── __init__.py
│   ├── conftest.py
│   ├── test_public_order.py
│   ├── test_validation.py
│   ├── test_admin_auth.py
│   ├── test_email_failure.py
│   ├── test_security_headers.py
│   └── test_sql_injection.py
├── scripts/
│   └── create_admin_hash.py
├── infrastructure/
│   └── main.bicep
├── .github/
│   └── workflows/
│       └── ci.yml
├── .env.example
├── .gitignore
├── requirements.txt
├── Dockerfile
├── docker-compose.yml
├── startup.sh
├── Makefile
├── alembic.ini
├── README.md
└── SECURITY.md
9. Environment Variables

Generate a complete .env.example with comments.

Include:

# Application
APP_NAME=Gift Order App
APP_ENV=development
APP_SECRET_KEY=change-me-to-a-long-random-secret-minimum-32-characters
BASE_URL=http://localhost:8000

# Organization
ORG_NAME=My Organization
LOGO_URL=/static/logo.png
GIFT_OPTIONS=Gift Basket,Premium Coffee Set,Gift Card,Flowers,Custom Gift

# Database
DATABASE_URL=sqlite:///./gift_orders.db

# Admin
ADMIN_USERNAME=admin
ADMIN_PASSWORD_HASH=replace-with-bcrypt-hash
ADMIN_SESSION_MINUTES=60

# Email
ORGANIZER_EMAIL=organizer@example.com
EMAIL_PROVIDER=smtp
SMTP_HOST=smtp.example.com
SMTP_PORT=587
SMTP_USERNAME=
SMTP_PASSWORD=
SMTP_FROM_ADDRESS=no-reply@example.com
SMTP_USE_TLS=true

# Security
COOKIE_SECURE=false
RATE_LIMIT_ORDER=5/minute
RATE_LIMIT_ADMIN=5/minute
ENABLE_HSTS=false

# Azure production
AZURE_KEY_VAULT_URL=

Add comments explaining that production values should be set in Azure App Service Application Settings and sensitive values should preferably be stored in Azure Key Vault.

10. DevSecOps Requirements

Include:

pytest
ruff
bandit
pip-audit
mypy if practical
GitHub Actions workflow
Makefile
Dockerfile using non-root user where practical

Makefile commands:

make install
make run
make test
make lint
make security-scan
make migrate
make docker-build
make docker-run
make hash-pw

GitHub Actions must run on push and pull request:

Checkout code
Set up Python 3.12
Install dependencies
Run ruff linting
Run pytest
Run bandit
Run pip-audit

Optional deployment to Azure App Service may be included but must be clearly disabled or documented unless secrets are configured.

11. Azure Deployment Requirements

README.md must include clear Azure deployment instructions.

Include steps for:

Creating a resource group
Creating an Azure App Service Plan
Creating an Azure App Service for Linux
Configuring Python runtime
Setting startup command
Setting environment variables in Azure App Service Configuration
Enabling HTTPS Only
Deploying code using Azure CLI
Optional deployment using GitHub Actions
Viewing logs
Configuring custom domain
Enabling managed TLS certificate
Using Azure SQL Database for production
Using Azure Key Vault references
Enabling Managed Identity
Optional Application Insights monitoring
Future option for Microsoft Entra ID admin authentication

Include Azure CLI commands similar to:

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

az webapp config appsettings set \
  --name gift-order-app \
  --resource-group gift-order-rg \
  --settings APP_SECRET_KEY="replace-me" ORGANIZER_EMAIL="organizer@example.com"

Explain that Azure App Service names must be globally unique.

12. README.md Requirements

README.md must be professional, beginner-friendly, and complete.

It must include:

Project overview
Key features
Architecture recommendation
Why FastAPI instead of Streamlit
Why Azure App Service instead of a VM
Why Azure SQL is recommended for production
Mermaid architecture diagram
Tech stack
Local setup instructions
Environment variable table
Database setup
Alembic migration commands
Email setup
Admin password hash generation
Running the app locally
Running tests
Docker instructions
Azure App Service deployment
Azure SQL production notes
Azure Key Vault and Managed Identity guidance
Custom domain and TLS guidance
Security checklist
Privacy and data handling notes
How to export order data
How to delete order data
Troubleshooting
Future enhancements
Assumptions made

Include this Mermaid diagram:

13. SECURITY.md Requirements

Create SECURITY.md with:

Supported versions
Responsible disclosure instructions
Secret-handling rules
Local .env warning
Azure Key Vault recommendation
Dependency scanning guidance
Data protection notes
What PII the app stores
Admin access recommendations
Admin password rotation steps
Secret rotation guide
Incident response checklist
14. Testing Requirements

Include tests for:

Homepage loads
CSRF token is present in forms
Valid order submission succeeds
Invalid input is rejected
Invalid gift choice is rejected
Missing consent is rejected
Honeypot bot submission is rejected
Admin page requires authentication
Admin login works with valid credentials
Admin login rejects invalid credentials
Security headers are present
Email failure does not prevent order storage
CSV export requires authentication
SQL injection-style input is treated safely as data
15. Coding Quality Requirements

Write clean, secure, maintainable code.

Use:

Type hints
Small functions
Separation of concerns
Clear module boundaries
Secure defaults
Meaningful error handling
No bare except
No hardcoded secrets
No unsafe SQL
Minimal comments only where useful
Accessible HTML labels and form fields
Mobile-friendly CSS
No unnecessary JavaScript
Consistent formatting

Separate responsibilities:

Routes handle HTTP
Services handle business logic
Models handle database
Schemas handle validation
Config handles environment variables
Security middleware handles headers
Auth module handles admin authentication
Email service handles notifications
16. Docker Requirements

Include:

Dockerfile
docker-compose.yml
Non-root user where practical
Minimal production image
Healthcheck if practical
Clear Docker commands in README

Docker commands should include:

docker build -t gift-order-app .
docker run --env-file .env -p 8000:8000 gift-order-app
17. Infrastructure as Code

Include an optional but useful infrastructure/main.bicep file for Azure resources.

It should define or document:

Resource group assumption
Azure App Service Plan
Linux Web App
App Service Application Settings
Managed Identity
Azure SQL Database
Key Vault
Optional Application Insights

If full Bicep implementation is too long, include a minimal working Bicep file plus clear README instructions.

18. Future Enhancements

Add a future enhancements section with:

Microsoft Entra ID login for admin
Azure Key Vault managed identity integration
Azure Application Insights monitoring
Azure Front Door and WAF
CAPTCHA or Cloudflare Turnstile
Email confirmation to member
Order status email notifications
CSV and Excel export improvements
Admin search and filtering
Role-based access control
Audit log table
Automated database backup strategy
Data retention automation
Azure SQL migration helper
Azure AD B2C for external member authentication
Azure OpenAI-powered admin summarization as a future optional idea only, not implemented now
19. Assumptions to Use

Use these assumptions unless contradicted:

The organization has fewer than 1000 orders per month.
SQLite is acceptable for local development and very small prototypes.
Azure SQL is recommended for production.
The public form does not require member login.
The admin uses a single admin account for version 1.
For real internal production use, Microsoft Entra ID is recommended.
Email is sent via SMTP using Gmail, Outlook, SendGrid, or another SMTP provider.
The user will replace app/static/logo.png with the real organization logo.
The app should be optimized for minimal operational overhead.
A custom domain is optional and does not replace Azure hosting.
Azure App Service with HTTPS Only and managed TLS is the recommended secure hosting approach.
20. Final Output Format

Generate the project in this exact order:

Concise architecture summary
Full folder tree
README.md
SECURITY.md
.env.example
.gitignore
requirements.txt
Makefile
Dockerfile
docker-compose.yml
startup.sh
alembic.ini
Alembic files
Python source files in app/
HTML templates
static/styles.css
Placeholder instructions for static/logo.png
Tests
scripts/create_admin_hash.py
.github/workflows/ci.yml
infrastructure/main.bicep
Local setup commands
Test commands
Docker commands
Azure deployment commands
Security checklist
Assumptions made

Every file must be shown as a separate code block with the filename before the block.

Do not truncate any file.
Generate complete, copy-paste-ready code.
The final project must be secure by design, beginner-friendly, maintainable, and deployable to Azure App Service after environment variables are configured.

Start now with the concise architecture summary, then generate the full project.