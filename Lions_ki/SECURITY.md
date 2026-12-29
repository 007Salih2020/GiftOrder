# Security Policy

## Supported versions

| Version | Supported          |
| ------- | ------------------ |
| 1.x     | :white_check_mark: |

## Reporting a vulnerability

If you discover a security vulnerability in this project, please report it
**privately**.

- Email: `security@example.org`
- Do **not** open a public GitHub issue containing reproduction details.
- Provide a clear description, reproduction steps, and impact.
- We aim to acknowledge reports within 5 business days.

We will not pursue legal action against good-faith researchers who follow
responsible disclosure.

## Secret handling rules

- **Never** commit `.env` files. The repository's `.gitignore` excludes them.
- Local development secrets live in `.env`. Production secrets live in
  Azure App Service Application Settings, ideally as **Key Vault references**
  using a system-assigned Managed Identity.
- Every secret must be rotatable. See "Secret rotation" below.
- The application never logs secrets, full names, emails, phone numbers,
  or shipping addresses. Only `order_id`, gift, quantity, and status
  transitions are logged.
- SMTP errors are logged without exception detail to avoid leaking host
  names or credentials.

## Local `.env` warning

The `.env` file is for local development only and should never be deployed
to production. In production, set all configuration values via Azure App
Service Application Settings.

## Azure Key Vault recommendation

For production, store the following as Key Vault secrets and reference them
from App Service:

- `APP_SECRET_KEY`
- `ADMIN_PASSWORD_HASH`
- `SMTP_PASSWORD`
- `DATABASE_URL` (for Azure SQL)

Reference syntax in an App Setting value:

```
@Microsoft.KeyVault(SecretUri=https://<vault>.vault.azure.net/secrets/<name>/)
```

The Bicep template in `infrastructure/main.bicep` grants the App Service's
managed identity the `Key Vault Secrets User` role automatically.

## Dependency scanning

The project ships with:

- `bandit` for static security analysis (`make security-scan`)
- `pip-audit` for known-CVE auditing of Python dependencies
- `ruff` for lint hygiene

CI runs all three on every push and pull request.

## Data protection

### What PII the app stores

| Field              | Purpose                            |
| ------------------ | ---------------------------------- |
| `full_name`        | Required to ship the gift          |
| `email`            | Required to confirm the order      |
| `phone`            | Optional contact                   |
| `shipping_address` | Required to ship the gift          |
| `notes`            | Optional member instructions       |
| `ip_hash`          | Salted hash, abuse tracking only   |

The application stores only what is necessary to fulfil a gift order, and
all order details are accessible only behind authenticated admin routes.

### GDPR-style considerations

Even if the operating organization is not strictly subject to GDPR:

- Members must explicitly opt in via a consent checkbox.
- A short privacy notice is shown on the public form.
- Data export is available via `/admin/orders.csv`.
- Data deletion can be performed by a privileged operator either through
  the admin dashboard (status `cancelled`) or directly with SQL:

  ```sql
  DELETE FROM orders WHERE id = :order_id;
  ```

Document the retention period in your organization's privacy notice.

## Admin access recommendations

- The default admin credentials shipped in `.env.example` MUST be replaced
  before any non-local use.
- Use a long, unique password (16+ characters). Generate the bcrypt hash
  with `make hash-pw`.
- Plan to migrate to **Microsoft Entra ID** for admin login when more than
  one operator is involved (see "Future enhancements" in README).

## Admin password rotation

1. Run `python scripts/create_admin_hash.py` to generate a new bcrypt hash.
2. Update `ADMIN_PASSWORD_HASH` in `.env` (local) or in App Service
   Configuration / Key Vault (production).
3. Restart the app. All existing sessions become invalid after the
   `ADMIN_SESSION_MINUTES` window.

## Secret rotation guide

| Secret                | Rotation cadence | How to rotate                                                  |
| --------------------- | ---------------- | -------------------------------------------------------------- |
| `APP_SECRET_KEY`      | quarterly        | Generate new value; update in Key Vault; restart app           |
| `ADMIN_PASSWORD_HASH` | every 90 days    | See "Admin password rotation"                                  |
| `SMTP_PASSWORD`       | per provider     | Rotate in SMTP provider; update Key Vault secret               |
| `DATABASE_URL`        | as needed        | Rotate Azure SQL credentials, update Key Vault, restart app    |

## Incident response checklist

- [ ] Identify and contain the affected component.
- [ ] Rotate any secret that may have been exposed.
- [ ] Invalidate all admin sessions (rotate `APP_SECRET_KEY`).
- [ ] Pull and review application logs.
- [ ] Notify affected members where required by policy or law.
- [ ] File a postmortem and add corrective tests.
