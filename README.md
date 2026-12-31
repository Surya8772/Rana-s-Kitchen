# RANA's Kitchen — QR Restaurant Ordering & Billing System

A complete, mobile-first QR dine-in ordering, kitchen display, billing, Razorpay/counter payment, WhatsApp e-bill, and owner admin system for **RANA's Kitchen - A Pure Veg Family Restaurant** (Okni, Hazaribagh, Jharkhand).

**Live Demo (Admin Dashboard):** https://rana-s-kitchen.pages.dev/dashboard <br>
**Live Demo (Menu Dashboard):** https://rana-s-kitchen.pages.dev/menu

---

## What This Project Does

1. **Customers (No App, No Login):**
   - Scan the printed QR code on their table (`/t/<token>`).
   - Browse the pure-veg menu with full-width food photos, search, Jain-friendly & mild-spice filters, spice-level indicators, quick **Add +** buttons on cards, and customizable item notes.
   - Open the item sheet for details and jump straight to the cart via **View cart**, with button-driven scrolling replacing thick native scrollbars across tabs, carousels, drawers, and admin tables.
   - Place orders (idempotent against double-taps/bad 4G), track live order status, cancel placed orders with a **Hold to Confirm** safety button, call a waiter, and request the bill with optional WhatsApp e-bill delivery.
   - Pay online via Razorpay (UPI/Card) or at the counter, download a PDF invoice, and leave star ratings and comments on the **Customer Reviews** page (`/reviews`).
2. **Kitchen & Counter Staff (`/kitchen/`):**
   - Live Server-Sent Events (SSE) board showing incoming orders, notes, waiter alerts, bill requests, unpaid bills, and one-tap sold-out toggles.
   - Advance orders (`placed` → `preparing` → `ready` → `served` or `cancelled` with reason), generate bills, reopen ordering, and record Cash/UPI counter payments.
3. **Owner Admin Dashboard (`/staff/login` → `/dashboard`):**
   - Role-based access (`owner`, `cashier`, `kitchen`), login rate limiting & lockout, and forced password change.
   - Today's KPIs, SQL analytics (top/bottom items, category revenue, peak hours, payment split, daily/weekly/monthly trends), filterable history & CSV export.
   - Menu & pricing manager (create/edit/archive, bulk % price preview/apply, drag-to-reorder, WebP photo upload, audit log).
   - Banners & offers studio (scheduled banners with 360px live phone preview + server-side percentage/flat offer rules).

---

## UI Micro-Interactions & Accessibility

The customer frontend uses Framer Motion and CSS design tokens with `prefers-reduced-motion` support across 12 micro-interactions:

- **Skeleton Handoff** — shimmer cards replace plain loading text on Menu, Orders, and Reviews.
- **Tag Pill Glide** — spring-animated active pill slides across category tabs.
- **Liquid Heart** — spring-pop favourite toggle on menu item cards.
- **Shared Element Transition** — smooth image transition from menu card to item sheet (`layoutId`).
- **Velocity Tilt** — pointer-velocity-sensitive 3D tilt on menu cards (`CardTilt`).
- **Haptic Detents** — feature-detected `navigator.vibrate()` pulses on add, quantity steppers, order placement, and review submit.
- **Number Roll** — animated numeric roll for prices, quantities, and decimal review averages.
- **Stack Recede** — subtle scale/opacity transitions between routes.
- **Hold to Confirm** — 700 ms long-press with circular SVG progress ring for cancelling orders.
- **Button to Progress** — inline spinner on **Place order** and confirmation pulse on **Add**.
- **Toggle Squash** — squash-and-stretch spring toggles for Jain-friendly and Mild-only filters.
- **Origin-Aware Menu** — waiter actions menu scales in from the tap/click origin.

All scrollable regions (category tabs, popular dishes, cart drawer list, item sheet, admin history table, and bulk price preview) use accessible `ScrollButtons` (`‹`/`›`, `↑`/`↓`) with native scrollbars hidden while preserving touch, wheel, and keyboard scrolling.

---

## Project Structure

```text
/backend      Django 5 + DRF APIs (menu, tables, orders, billing, staff, offers, reviews), kitchen board, PDF & WhatsApp billing
/frontend     React + TypeScript + Vite customer menu, orders, reviews, and owner admin dashboard
/docs         Architecture decisions, security reports, WhatsApp setup, privacy & image briefs
```

---

## Option A: Run Locally (Recommended for Development)

### 1. Prerequisites
- **Python 3.12+**
- **Node.js 20+** and **npm**
- **Git**

### 2. Environment File (`.env`)
Copy `.env.example` to `.env` at the repo root and adjust if needed:
```powershell
copy .env.example .env
```
For local phone QR testing on Wi-Fi, find your PC's Wi-Fi IPv4 address (`ipconfig`) and set `SITE_URL` in `.env`:
```env
SITE_URL=http://<YOUR-LAN-IP>:5173
```

### 3. Backend Setup & Start (Terminal 1)
```powershell
cd "D:\RANA'S Kitchen\backend"
pip install -r requirements.txt

# Use local SQLite for quick dev (or Postgres via DATABASE_URL in .env)
$env:DATABASE_URL="sqlite:///dev.sqlite3"

# Apply database migrations
python manage.py migrate

# Seed the 62 pure-veg menu items and 8 tables (safe to re-run)
python manage.py seed_menu
python manage.py seed_tables

# Attach food photos from backend/media/food/ to menu items
python manage.py attach_food_photos

# Generate printable A6 table-tent QR PDFs in backend/qr_sheets/
python manage.py generate_qr_sheets

# Create an owner/admin user if you don't have one yet
python manage.py createsuperuser

# Start the backend server (accessible on LAN)
python manage.py runserver 0.0.0.0:8000
```

### 4. Frontend Setup & Start (Terminal 2)
```powershell
cd "D:\RANA'S Kitchen\frontend"
npm install
npm run dev -- --host
```

### 5. Optional: Background Worker for WhatsApp Retries
If Redis is running (e.g. via Docker), start the RQ worker so WhatsApp e-bills retry with exponential backoff:
```powershell
cd "D:\RANA'S Kitchen\backend"
$env:DATABASE_URL="sqlite:///dev.sqlite3"
rq worker --url redis://localhost:6379/0
```
*(If Redis is not running, the backend safely falls back to inline delivery/mock mode without failing payments.)*

---

## Option B: Run Everything with Docker Compose

1. Make sure `.env` exists at the repo root.
2. Start PostgreSQL, Redis, Django backend, RQ worker, and Vite frontend:
   ```powershell
   docker compose up --build
   ```
3. In another terminal, seed menu, tables, and QR sheets inside the backend container:
   ```powershell
   docker compose exec backend python manage.py seed_menu
   docker compose exec backend python manage.py seed_tables
   docker compose exec backend python manage.py attach_food_photos
   docker compose exec backend python manage.py generate_qr_sheets
   docker compose exec backend python manage.py createsuperuser
   ```

---

## Key URLs

- **Customer Table QR Entry:** `http://<YOUR-LAN-IP>:5173/t/<qr_token>`
- **Customer Menu:** `http://localhost:5173/menu`
- **Customer Orders & Bill:** `http://localhost:5173/orders`
- **Customer Reviews:** `http://localhost:5173/reviews` (`GET` / `POST /api/v1/reviews/`)
- **Kitchen & Counter Board:** `http://127.0.0.1:8000/kitchen/`
- **Owner Admin Dashboard:** `http://localhost:5173/staff/login` → `/dashboard`
- **Django Admin:** `http://127.0.0.1:8000/admin/`
- **Health Check:** `http://127.0.0.1:8000/health/`

---

## Useful Management Commands

| Command | What it does |
| --- | --- |
| `python manage.py seed_menu` | Loads all 62 pure-veg menu items (idempotent). |
| `python manage.py seed_tables` | Creates Tables 1–8 with unique QR tokens. |
| `python manage.py attach_food_photos` | Links photos in `backend/media/food/` to matching `MenuItem`s. |
| `python manage.py generate_qr_sheets` | Generates A6 table-tent QR PDFs in `backend/qr_sheets/` using `SITE_URL`. |

---

## Tests, Linting & Security Checks

### Backend
```powershell
cd "D:\RANA'S Kitchen\backend"
$env:DATABASE_URL="sqlite:///:memory:"
python manage.py test
ruff check .
```

### Frontend
```powershell
cd "D:\RANA'S Kitchen\frontend"
npm run lint
npm test
npm run build
npm audit --omit=dev
```

### SonarQube Secrets Scan
```powershell
sonar analyze secrets backend frontend/src
```

---

## Troubleshooting

- **Phone says `ERR_ADDRESS_UNREACHABLE` when scanning a QR:**
  1. Your PC's Wi-Fi IP probably changed. Run `ipconfig` to find the new IPv4 address.
  2. Update `SITE_URL=http://<NEW-IP>:5173` in `.env`.
  3. Re-run `python manage.py generate_qr_sheets` in `backend/` and scan the updated QR.
  4. Confirm both phone and PC are on the same Wi-Fi and `npm run dev -- --host` is running.
- **"Razorpay credentials are not configured":**
  Add `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, and `RAZORPAY_WEBHOOK_SECRET` (Test Mode) to `.env` and restart the backend. See [DECISIONS.md](DECISIONS.md) for the Razorpay go-live checklist and [docs/whatsapp-setup.md](docs/whatsapp-setup.md) for WhatsApp Business Cloud API setup.
