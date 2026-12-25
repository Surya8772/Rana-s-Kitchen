# Go-Live Checklist (Render + Supabase + Cloudflare Pages)

Use this checklist before switching from demo/test mode to live restaurant traffic.

## 1. Database (Supabase — Free PostgreSQL)
- [ ] Create a Supabase project in **South Asia (Mumbai)** (`ap-south-1`).
- [ ] Copy the **Session Pooler** or **Direct** PostgreSQL connection string (`postgresql://postgres.<ref>:<password>@...`).
- [ ] Run initial migrations & seed once from local or Render shell:
  ```sh
  python manage.py migrate
  python manage.py seed_menu
  python manage.py seed_tables
  python manage.py attach_food_photos
  python manage.py createsuperuser
  ```

## 2. Backend (Render — Free Docker Web Service)
- [ ] Import the GitHub repo on Render (`render.yaml` is at repo root).
- [ ] Set environment variables on Render:
  - `DJANGO_DEBUG=false`
  - `DJANGO_SECRET_KEY=<generated>`
  - `ALLOWED_HOSTS=<your-render-app>.onrender.com`
  - `CSRF_TRUSTED_ORIGINS=https://<your-cloudflare-pages-domain>`
  - `DATABASE_URL=<supabase-postgres-url>`
  - `SITE_URL=https://<your-cloudflare-pages-domain>`
  - `SENTRY_DSN=<optional-sentry-dsn>`
- [ ] Verify `https://<your-render-app>.onrender.com/health/` returns `{"status":"ok"}`.

## 3. Frontend (Cloudflare Pages — Free Tier)
- [ ] Connect GitHub repo to Cloudflare Pages:
  - **Root directory:** `frontend`
  - **Build command:** `npm run build`
  - **Build output directory:** `dist`
  - **Env var:** `VITE_API_URL=https://<your-render-app>.onrender.com/api`
- [ ] Verify `/menu` and `/staff/login` load over HTTPS.

## 4. Restaurant Details, Tax & Staff (`/dashboard`)
- [ ] Sign in at `/staff/login` with your owner account.
- [ ] Open `/dashboard/settings` and fill in real **Phone**, **Email**, **GSTIN**, **FSSAI number**, and verify **GST rate** (`10.00%` = 5% CGST + 5% SGST, or as confirmed by your accountant).
- [ ] Open `/dashboard/staff` and create separate accounts for **Cashier** and **Kitchen** (forced password change on first login).

## 5. Payments & WhatsApp
- [ ] **Razorpay Live Mode:** Switch Razorpay Dashboard to Live Mode, copy `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, and `RAZORPAY_WEBHOOK_SECRET` into Render env vars, and set webhook URL to `https://<your-render-app>.onrender.com/api/v1/payments/razorpay/webhook/`.
- [ ] **WhatsApp Business Cloud API:** Follow [docs/whatsapp-setup.md](whatsapp-setup.md), get the `ranas_kitchen_ebill` utility template approved, and add `WHATSAPP_ACCESS_TOKEN`, `WHATSAPP_PHONE_NUMBER_ID`, `WHATSAPP_VERIFY_TOKEN`, and `WHATSAPP_APP_SECRET` to Render.

## 6. Tables & Physical QR Sheets
- [ ] Run `SITE_URL=https://<your-cloudflare-pages-domain> python manage.py generate_qr_sheets`.
- [ ] Print all 8 A6 table tents (`backend/qr_sheets/table_1_qr.pdf` … `table_8_qr.pdf`).
- [ ] Scan and test every table (1–8) from a phone on mobile data (4G/5G).
