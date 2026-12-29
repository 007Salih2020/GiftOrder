# Security Policy

## Supported Versions

| Version | Supported |
| --- | --- |
| 1.x | Yes |
| < 1.0 | No |

## Responsible Disclosure

If you discover a security issue, do not open a public issue with exploit details.

1. Send a private report to the project owner or security contact for the organization.
2. Include affected version, reproduction steps, impact, and any mitigation ideas.
3. Allow reasonable time for triage, fix development, and coordinated disclosure.

If email is used for reports, prefer an encrypted mailbox when possible.

## Secret Handling Rules

- Never commit `.env`, Azure secrets, SMTP credentials, or admin password material.
- Store `APP_SECRET_KEY`, `ADMIN_PASSWORD_HASH`, `SMTP_PASSWORD`, and production database credentials in Azure App Service Application Settings or Azure Key Vault references.
- Keep the admin password in plaintext only long enough to generate a bcrypt hash, then discard it.
- Rotate credentials immediately after suspected exposure.

## Local `.env` Warning

The local `.env` file is for development only. It may contain sensitive values and must stay out of source control. Use `.env.example` as the template for new environments.

## Azure Key Vault Recommendation

For production:

- Enable a system-assigned managed identity on Azure App Service.
- Grant that identity `Key Vault Secrets User` access on the target vault.
- Store application secrets in Key Vault.
- Reference them from App Service configuration instead of copying secret values into deployment pipelines.

## Dependency Scanning Guidance

- Run `ruff check .` before each release.
- Run `pytest` to verify authentication, CSRF, rate limiting, and security headers still behave as expected.
- Run `bandit -r app scripts ui.py` for static security checks.
- Run `pip-audit -r requirements.txt` to identify known vulnerable packages.
- Review dependency updates before promoting them to production.

## Data Protection Notes

The application stores:

- Member full name
- Email address
- Phone number, if provided
- Shipping address
- Gift choice
- Quantity
- Optional notes
- Consent status
- Order status
- Submission timestamps
- A salted hash of the requester IP address for abuse tracking

The app intentionally does not store payment information, government identifiers, or raw client IP addresses.

## Admin Access Recommendations

- Use a unique strong password for the single admin account in version 1.
- Rotate the admin password on a defined schedule and after staff changes.
- Restrict who can access `/admin/*`.
- Prefer Microsoft Entra ID or another centralized identity provider for production evolution.
- Use HTTPS only in every non-local environment.

## Admin Password Rotation Steps

1. Generate a new bcrypt hash with `python scripts/create_admin_hash.py`.
2. Update `ADMIN_PASSWORD_HASH` in `.env` for local use or Azure App Service Configuration for production.
3. Restart the application.
4. Verify old credentials no longer work.
5. Record the rotation event in operational documentation.

## Secret Rotation Guide

Rotate these values if compromise is suspected or on a scheduled basis:

- `APP_SECRET_KEY`
- `ADMIN_PASSWORD_HASH`
- `SMTP_PASSWORD`
- `DATABASE_URL` credentials

Recommended process:

1. Create the replacement secret in Azure Key Vault or your approved secret store.
2. Update the App Service setting or Key Vault reference.
3. Restart the app.
4. Re-test admin login, public form submission, and email delivery.
5. Revoke or delete the old secret.

## Incident Response Checklist

1. Triage the report and scope affected systems.
2. Restrict access if active abuse is occurring.
3. Rotate exposed secrets.
4. Review admin access and recent deployment activity.
5. Check logs for suspicious rate-limit spikes, failed admin logins, and unusual order activity.
6. Patch the vulnerability and redeploy.
7. Validate the fix with tests and a targeted regression review.
8. Notify stakeholders if personal data exposure is confirmed or reasonably suspected.

## GDPR-Style Considerations

Even if the organization is not legally required to follow GDPR, the app is designed around the same practical principles:

- Data minimization: only collect information necessary to fulfill the gift order.
- Purpose limitation: use order data only for fulfillment and administration.
- Access restriction: full order details are available only to authenticated admins.
- Deletion support: records can be deleted manually through the database when requested or when retention limits require it.
- Security by design: CSRF protection, session hardening, rate limiting, and secure headers are enabled from the start.
