# BME LINK — Backend Starter (MVP)

This is a starter backend for the BME LINK website. It is not yet a production-ready medical-services marketplace.

## Included
- Customer, engineer, and hospital account registration
- Login/logout using server-side session cookies
- Central service-request storage
- Hospital contract inquiry storage
- Admin-only request listing and quote/status updates
- Environment-based database and admin configuration
- Static frontend served by Flask from `static/index.html`

## Before deployment
1. Replace `static/index.html` with the current website `index.html`.
2. Set a long random `SECRET_KEY`.
3. Set `DATABASE_URL` to a managed PostgreSQL database.
4. Set `ADMIN_EMAIL` and a strong `ADMIN_PASSWORD`.
5. Deploy with Python 3.11+ and `gunicorn app:app`.
6. Add HTTPS and configure secure cookie settings at the hosting provider.
7. Add CSRF protection, rate limiting, email/phone verification, backups, monitoring, and privacy/terms pages before public commercial use.

## Local run
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
python app.py
```
Open http://127.0.0.1:5000

## Environment variables
- `SECRET_KEY` — required strong random secret in deployment
- `DATABASE_URL` — PostgreSQL URL in deployment; SQLite is used locally by default
- `ADMIN_EMAIL` — initial administrator email
- `ADMIN_PASSWORD` — initial administrator password (strong, unique)

## API endpoints
- `GET /api/health`
- `POST /api/register`
- `POST /api/login`
- `POST /api/logout`
- `GET /api/me`
- `POST /api/service-requests`
- `POST /api/engineer-applications`
- `POST /api/hospital-inquiries`
- `GET /api/admin/requests` (admin)
- `PATCH /api/admin/requests/<id>` (admin)
- `GET /api/admin/hospital-inquiries` (admin)

JSON is expected for POST/PATCH endpoints.

## Business rules not yet implemented
- GPS-based nearest qualified engineer assignment
- Payment gateway integration and payouts
- Commission calculation and settlement (the planned 15% must be applied to labor only, not spare parts or travel)
- Verified engineer approval workflow
- Real-time notifications and customer-facing dashboards
- Hospital contract management and recurring maintenance schedules

## Important
This package is a development starter. Do not use it to collect real customer data or payments until security hardening, testing, privacy/legal review, and production deployment are completed. Never put passwords, API keys, or payment secrets in GitHub.
