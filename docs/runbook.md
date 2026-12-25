# Operations Runbook — RANA's Kitchen

## 1. Kitchen Screen Goes Blank or Live Updates Disconnect

1. **Check the connection badge:** On `/kitchen/`, look at the status pill (`Live updates connected` vs `Live updates reconnecting…`).
2. **Refresh & verify auth:** Press `Ctrl+R`. If redirected to `/admin/login/?next=/kitchen/`, sign back in with a `kitchen` or `owner` account.
3. **Check backend & health endpoint:**
   ```sh
   curl -fsS https://<domain>/health/
   docker compose -f docker-compose.prod.yml ps
   docker compose -f docker-compose.prod.yml logs --tail=100 backend
   ```
4. **If SSE is buffered by an upstream proxy:** Confirm `deploy/Caddyfile` has `flush_interval -1` on `/api/v1/orders/stream/*`.
5. **Emergency fallback:** Staff can reload `/kitchen/` every 30 seconds (the page is server-rendered with all current orders, alerts, and bill requests) while backend/proxy is restarted.

---

## 2. Payment Webhooks Fail (Razorpay)

1. **Verify webhook secret & URL:** Confirm `RAZORPAY_WEBHOOK_SECRET` in `.env` matches the Razorpay Dashboard webhook (`https://<domain>/api/v1/payments/razorpay/webhook/`).
2. **Inspect backend logs:**
   ```sh
   docker compose -f docker-compose.prod.yml logs --tail=200 backend | grep -i razorpay
   ```
   - `403 Invalid signature`: `RAZORPAY_WEBHOOK_SECRET` mismatch.
   - `502 Could not verify payment`: Razorpay API timeout or `RAZORPAY_KEY_ID` / `RAZORPAY_KEY_SECRET` mismatch.
3. **Reconcile a paid customer immediately (do not make them wait):**
   - Check the Razorpay Dashboard for the captured payment matching the customer's invoice number (`RK-YYYY-YY-NNNN`).
   - On `/kitchen/` or `/admin/billing/bill/`, mark the bill settled via **Mark Paid (UPI)** so the table session closes and the customer receives their e-bill.

---

## 3. WhatsApp E-Bill Sends Fail

1. **Customer never gets blocked:** Every issued/paid bill always shows a signed, expiring **Download PDF e-bill** link (`/api/v1/bills/public/<token>/?download=1`) on screen.
2. **Inspect RQ worker & Redis:**
   ```sh
   docker compose -f docker-compose.prod.yml ps worker redis
   docker compose -f docker-compose.prod.yml logs --tail=150 worker
   ```
3. **Check delivery status & errors:** Open `/admin/billing/whatsappdelivery/` (or inspect `deliveries` in `/dashboard/history` → Bills) to see `status`, `attempt_count`, and `last_error`.
4. **Resend or fix typo:** Counter staff can resend or correct the customer's number via `POST /api/v1/counter/bills/<id>/resend-whatsapp/` (unless the customer opted out).

---

## 4. Monitoring, Logs & Uptime

- **Error tracking:** Set `SENTRY_DSN` in `.env` to enable Sentry error & performance monitoring (`traces_sample_rate=0.1`, PII disabled).
- **Structured logs:** Django logs to stdout as `timestamp level=... logger=... msg=...` (view with `docker compose -f docker-compose.prod.yml logs -f`).
- **Uptime monitoring:** Configure UptimeRobot or Better Stack to poll `https://<domain>/health/` every 1–5 minutes and alert via email/SMS on non-200 responses.

---

## 5. Nightly Backups & Tested Restore Procedure

### Automated Nightly Cron (on VPS)
```cron
30 2 * * * cd /opt/ranas-kitchen && BACKUP_REMOTE=b2:ranas-kitchen-backups ./scripts/backup_db.sh >> /var/log/ranas-backup.log 2>&1
```

### Restore Procedure (Production Postgres)
```sh
./scripts/restore_db.sh /var/backups/ranas-kitchen/ranas_YYYYMMDD_HHMMSS.sql.gz
```

### Tested Local Restore Verification (2026-12-26)
Verified against `backend/dev.sqlite3` using Python's `sqlite3.Connection.backup()` API:
1. Backed up `dev.sqlite3` to a temporary snapshot file.
2. Restored the snapshot into a fresh temporary SQLite file.
3. Ran `MenuItem.objects.count()` (62), `Table.objects.count()` (8), and `django.core.management.call_command("check")` against the restored database — all counts matched and `check` passed with 0 issues.

---

## 6. Free Portfolio Hosting Guide (₹0/month)

- **Frontend:** Deploy `frontend/` on **Vercel** or **Cloudflare Pages** (free tier). `frontend/vercel.json` handles SPA routing. Set `VITE_API_URL=https://<your-render-app>.onrender.com/api` if hosting frontend separately, or proxy `/api/*` and `/media/*` to your backend.
- **Backend:** Deploy via `render.yaml` on **Render** (Free Web Service using `backend/Dockerfile.prod` + `/health/` check).
- **Database:** **Neon** or **Supabase** free-tier PostgreSQL (`DATABASE_URL` env var).
- **Keep-warm (optional):** **UptimeRobot** free tier pinging `/health/` every 5 minutes.

