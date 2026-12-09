# MobStore

> A responsive electronics e-commerce storefront and IMEI-based warranty/service management platform built with Flask and PostgreSQL.

**Live Production:** https://mob-store-seven.vercel.app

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
python -m py_compile app.py
gunicorn app:app
```

## Security & License

* Security disclosure guidelines: [SECURITY.md](./SECURITY.md)
* License: [MIT](./LICENSE)
