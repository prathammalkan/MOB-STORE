# MobStore

[![CI](https://github.com/prathammalkan/MOB-STORE/actions/workflows/ci.yml/badge.svg)](https://github.com/prathammalkan/MOB-STORE/actions/workflows/ci.yml)
[![Live Production](https://img.shields.io/badge/Live-Vercel-000000?style=flat-square&logo=vercel)](https://mob-store-seven.vercel.app)
[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square)](./LICENSE)
[![Security Policy](https://img.shields.io/badge/Security-Policy-green.svg?style=flat-square)](./SECURITY.md)

> A responsive electronics e-commerce storefront and IMEI-based warranty/service management platform built with Flask and PostgreSQL.

**Live Production:** https://mob-store-seven.vercel.app

## Architecture & Security Highlights

- **Concurrency-Safe Checkout:** Atomic PostgreSQL `SELECT ... FOR UPDATE` inventory reservation locks prevent overselling under concurrent checkouts.
- **Fail-Closed Auth & Session Security:** Requires `>= 32`-char `SECRET_KEY` and `ADMIN_PASSWORD` in production (`FLASK_ENV=production`), `HttpOnly` / `SameSite=Lax` / `Secure` cookies, and HMAC-verified CSRF tokens on state mutations.
- **IMEI Warranty & Service Queue:** Strict state-machine status whitelists for customer IMEI service tickets and admin inventory/order analytics.

## Features

- Responsive storefront with product search, filtering, and sorting
- Customer registration, login, cart, atomic transactional checkout (`FOR UPDATE` stock locks), and order history
- IMEI-based warranty & service request workflow with strict status whitelists
- Admin dashboard for inventory management, orders, revenue stats, and service queues
- HMAC CSRF token verification on session-backed mutations, HTTP-only/SameSite/Secure production cookies, and Cloudinary/extension-validated uploads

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

The suite stubs the database layer and exercises the security-critical behaviour through Flask's test client:

- **CSRF:** every mutating request is rejected without a valid token (form field or `X-CSRF-Token` header).
- **Auth:** login success and failure paths, session rotation on login (session-fixation defence), logout, login-required and admin-required gates, and customer sessions being denied admin access.
- **Fail-closed config:** the app refuses to boot in production with a weak `SECRET_KEY`.
- **Hardening:** security headers, `HttpOnly`/`SameSite` cookies, and error responses that never leak internals.
- **Helpers:** URL allow-listing, IMEI generation, currency formatting, product normalisation.

## Security & License

* Security disclosure guidelines: [SECURITY.md](./SECURITY.md)
* License: [MIT](./LICENSE)
