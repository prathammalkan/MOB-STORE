# MobStore — Electronics Storefront with IMEI Service Requests

[![CI](https://github.com/prathammalkan/MOB-STORE/actions/workflows/ci.yml/badge.svg)](https://github.com/prathammalkan/MOB-STORE/actions/workflows/ci.yml)
[![Live Production](https://img.shields.io/badge/Live-Vercel-000000?style=flat-square&logo=vercel)](https://mob-store-seven.vercel.app)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square)](./LICENSE)
[![Security Policy](https://img.shields.io/badge/Security-Policy-green.svg?style=flat-square)](./SECURITY.md)

> A Flask and PostgreSQL electronics storefront with cart, transactional checkout, order invoices, an admin dashboard and IMEI-linked service requests, covered by 38 pytest tests.

**Live Production:** https://mob-store-seven.vercel.app

## Motive

Small and mid-sized mobile/electronics retailers often manage device sales, IMEI warranty records, and repair status updates across disconnected paper bills, leaving inventory vulnerable to overselling during concurrent orders. **MobStore** unifies storefront commerce, atomic stock locking, digital invoices, and repair queues into one fail-closed Flask + PostgreSQL portal.

## What It Contains

* **Customer Storefront (`app.py`):** Discovery (`/`, `/store` search/filter/sort, `/product/<id>`), registration/auth (`/register`, `/login`, `/logout`), cart mutations (`/add_to_cart/<id>`, `/cart`, `/update_cart/<id>`, `/remove_cart/<id>`), transactional checkout (`/checkout`), order invoices (`/invoice/<id>`, `/orders`), and IMEI repair intake (`/service`).
* **Admin Operations (`/admin`):** Role-protected `/admin`, `/admin_logout`, `/admin_dashboard`, `/admin/product/<id>/edit`, `/delete_product/<id>`, `/admin/order/<id>/status`, and `/admin/service/<id>/status`.
* **Security & Test Suite (`tests/test_app.py`):** `38` database-stubbed pytest unit tests validating CSRF checks, session rotation on login, fail-closed `SECRET_KEY`, cookie security flags, error redaction, URL allow-listing, and IMEI formatting.

## Core Use Cases

1. **Inventory-Locked Electronics Checkout:** Shoppers place orders backed by PostgreSQL `SELECT ... FOR UPDATE` row locks so stock cannot go negative under concurrency.
2. **Digital Invoices & Post-Sale IMEI Servicing:** Each purchase assigns generated device IMEIs; buyers submit repair requests (`/service`) tracked against status whitelists.
3. **Retail Admin Control:** Staff upload media via Cloudinary (`upload_product_image`), update stock/pricing, and manage fulfillment/service queues behind `admin_required` gates.

## How It Works — Procedures & Workflows

1. **Fail-Closed Startup & Session Security:** When `FLASK_ENV=production`, boot enforces a `>= 32`-char `SECRET_KEY` and explicit `ADMIN_PASSWORD`. Logins rotate session identifiers cleanly, while cookies enforce `HttpOnly`, `SameSite=Lax`, and `Secure`.
2. **HMAC CSRF Enforcement:** `_security_before_request` validates CSRF tokens (`form` or `X-CSRF-Token`) before mutating routes execute.
3. **Atomic Transactional Checkout:** `POST /checkout` locks product rows via `SELECT ... FOR UPDATE`, computes authoritative totals, deducts stock, records invoices/IMEIs, and renders `/invoice/<order_id>`.

## Setup

```bash
git clone https://github.com/prathammalkan/MOB-STORE.git
cd MOB-STORE
python -m venv venv
# Windows: venv\Scripts\activate | Linux/macOS: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

**Environment Variables (`.env`):**

| Variable | Description |
| :--- | :--- |
| `SECRET_KEY` | Cryptographically random session secret (`>= 32` characters **required** in production; fail-closed) |
| `DATABASE_URL` | PostgreSQL connection string (`postgresql://...`) |
| `ADMIN_USERNAME` | Admin login username |
| `ADMIN_PASSWORD` | Admin login password (**required**) |
| `FLASK_ENV` | Set to `production` to enforce Secure cookies and strict production checks |
| `CLOUDINARY_*` | Optional Cloudinary upload credentials |

## Run & Verify

```bash
pip install -r requirements-dev.txt
python -m py_compile app.py
python -m pytest -q tests   # 38 unit tests, no database required
gunicorn app:app
```

### Test coverage

The suite stubs the database layer and exercises security-critical behaviour through Flask's test client:

- **CSRF:** every mutating request is rejected without a valid token (form field or `X-CSRF-Token` header).
- **Auth:** login success/failure paths, session rotation on login (session-fixation defence), logout, and customer vs. admin role gates.
- **Fail-closed config:** refuses to boot in production with a weak `SECRET_KEY`.
- **Hardening:** security headers, `HttpOnly`/`SameSite` cookies, error redaction, URL allow-listing, IMEI generation, and currency normalization.

## Security & License

* Disclosure Policy: [SECURITY.md](./SECURITY.md)
* License: [MIT](./LICENSE)
