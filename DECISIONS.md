# Decisions

## Step 1.1

- Django 5.1 (not 5.0) to support Python 3.13 available locally. Would revisit if
  deployment target pins Python 3.12 exactly.
- Singleton RestaurantSettings enforced by `save()` setting pk=1; `load()` returns
  `filter(pk=1).first()` so no invalid empty row is created on first access.
  Revisit if we need multi-location support.
- price_paise stored as PositiveIntegerField (gives DB-level price > 0 constraint).
- Frontend fonts: system font stack (Georgia/Cambria for headings, system-ui for UI)
  used as a fallback until self-hosted Young Serif + Hanken Grotesk font files are
  added. Recorded here so it is not forgotten; does not change design. No render-blocking
  CDN fonts.
- Background jobs queue: not chosen yet (Celery vs RQ decided in Phase 3).
- Table PIN, Razorpay, WhatsApp: all deferred to later phases; credentials live in .env only.

## Step 1.2

- Cart state: Zustand store with `menuItemId + quantity` only; prices are never stored in the cart and are always re-read from the API (prevents client price tampering).
- Persistence: Zustand `persist` middleware targeting sessionStorage with a safe in-memory fallback when storage is unavailable (private mode, disabled storage). Cart survives tab refresh within a session.
- UI surfaces: item bottom sheet for add/qty/note; persistent floating cart bar; slide-out cart drawer. Drawer total computed from API-fetched prices, not cart-stored values.
- Keyboard/screen-reader: cards are tabbable buttons (Enter/Space), aria-labels on all cart controls, focus-visible outlines, sold-out items disabled and announced.
- Playwright/Lighthouse verification deferred to Phase 2 gate per master prompt.

## Docker (infrastructure)

- Docker Desktop installed at `C:\Users\surya\AppData\Local\Programs\DockerDesktop\`; the `resources\bin` directory (containing `docker.exe`, `docker-compose.exe`, `docker-credential-desktop.exe`) must be on `%PATH%` for `docker compose` to authenticate and pull images. Without it, builds fail with `docker-credential-desktop: executable file not found`.
- `.env` created from `.env.example` (not committed) with `DJANGO_DEBUG=true`, `ALLOWED_HOSTS=localhost,127.0.0.1`, default `DATABASE_URL`, `SITE_NAME`.
- `docker compose up --build` verified end-to-end: 4 containers healthy, migrations applied, 62 items seeded, API and frontend reachable.

## Step 2.1

- Token: `secrets.token_urlsafe(32)` — high-entropy, non-sequential, unique. Stored as `qr_token` on `Table`. Rotatable via admin action. Old tokens invalidate immediately on rotation.
- Session: `TableSession` per table, shared by all phones at that table. Stored in `ranas_table_session` cookie (HttpOnly, Secure in production, SameSite=Lax). Idle timeout default 4 hours (configurable per session via `idle_timeout_minutes`).
- Session creation rate-limited to 30/minute (DRF `AnonRateThrottle` subclass).
- Cookie `secure=False` in DEBUG (dev over HTTP), `secure=True` in production (HTTPS).
- Cross-origin: frontend and backend run on different ports in dev (Vite proxy). Cookie works through the proxy since browser sees same origin (`localhost:5173`). In production, frontend and backend must be on the same domain or CORS with credentials must be configured.
- QR target comes from `SITE_URL` (a full origin, e.g. `http://192.168.1.114:5173` in dev, `https://domain` in production). It replaces the earlier `SITE_DOMAIN` guess, which produced `https://localhost/...` QR codes no phone could open. Dev requires the Vite server on all interfaces (`host: true`) and `changeOrigin: true` so Django accepts the proxied Host header.
- QR sheets: `qrcode[pil]` for QR image + `reportlab` for A6 PDF. One PDF per table, saved to `qr_sheets/` (gitignored).
- Two phones at the same table share one session: `SessionCreateView` finds an existing open session for the table or creates a new one.

## Step 2.2

- Separate `orders` app: `Order` belongs to `TableSession`; `OrderItem` snapshots `name` and `price_paise` at order time so later menu edits never rewrite history.
- Server re-pricing: the order endpoint accepts only `menu_item_id` + `quantity` (anything else in the payload is ignored) and reads prices and availability from the DB.
- Duplicate lines for the same item are merged server-side (quantities summed) before validation.
- Limits: 20 units per item, 50 lines per order, 10 order creations per minute per client (POST only; listing orders is not throttled).
- Idempotency: client sends an `Idempotency-Key` header (max 64 chars, required). Unique `(table_session, idempotency_key)`; a repeat returns the existing order with 200. Concurrent duplicates are caught by `IntegrityError` and resolved to the stored order. Client reuses the key on retry and discards it after success.
- Guest table sessions: orders require an open, unexpired session cookie (403 otherwise). Shared lookup in `tables/sessions.py` ignores malformed cookie values instead of raising.
- Order status starts at `placed` only; kitchen transitions and realtime updates belong to the next step.
- Totals are the sum of server-priced line totals. No GST or other charges are applied yet; `gst_rate_percent` exists in settings but billing is a later step.
- Frontend idempotency key uses `crypto.randomUUID` with a time+random fallback because phone testing over LAN http is not a secure context and lacks `randomUUID`.
- The customer orders page lives at `/orders` and is reachable only with a table session; the header shows an Orders link when one exists.

## Step 2.3

- Order status lifecycle: placed → preparing → eady → served, plus cancelled. Transitions are staff-only via POST /api/v1/orders/<id>/status/.
- Server-sent events (GET /api/v1/orders/stream/) push the full order list whenever any order's updated_at changes. Shortcut: long-polls every 3s, ties up one worker per connection — fine for dev/single-kiosk; production should use Redis pub/sub or Django Channels.
- Kitchen dashboard is a Django TemplateView at /kitchen/ (server-rendered, staff-only) rather than a React page, keeping it simple and reusing Django's staff auth. Brand-styled with the same logo and design tokens as the admin.
- Customer /orders page connects to the SSE stream via EventSource and re-fetches orders on init/update events; shows a live connection status indicator.
- No WebSocket/Channels dependency added; SSE is the smallest complete realtime solution for this step.
- Kitchen and SSE endpoints return 403 for non-staff and anonymous users. Customers are scoped to their own table session via the existing `ranas_table_session` cookie.

## Step 2.4

- Waiter calls (`WaiterCall`) are stored in `orders` alongside `OrderEvent` rather than a separate app, keeping table-session alerts and kitchen SSE in one stream. Rate-limited to 3/minute per table session.
- Staff order cancellation requires a non-empty `reason` (saved as `cancel_reason` and logged to `OrderEvent`); customers may cancel their own order only while status is `placed`.
- Menu sold-out toggles (`POST /api/v1/menu/items/<id>/availability/`) are reflected on the customer menu via a 15-second `refetchInterval` in TanStack Query (shortcut: avoids adding a separate menu SSE stream in Phase 2; revisit if instant push is needed).
- Security review (End of Phase 2): removed `@csrf_exempt` from `OrderStatusTransitionView`, restricted `SessionCloseView` to `is_staff`, removed `pin` from `TableSessionSerializer`, enforced `get_open_session` on customer `order_stream`, and escaped HTML in `kitchen.html` SSE rendering.

## Step 3.1

- Dedicated `billing` app (`InvoiceSequence`, `BillRequest`, `Bill`, `BillLine`, `CreditNote`) rather than adding billing tables into `orders`.
- Tax placeholder: `RestaurantSettings.gst_rate_percent` defaults to `None` (`0.00%` applied) and `gst_inclusive` defaults to `False` until confirmed with the restaurant's accountant. CGST and SGST are split evenly (`tax // 2` and `tax - cgst`) in integer paise; total is rounded half-up to the nearest ₹1 (`100` paise).
- Invoice numbers use `RK-<YYYY-YY>-<0001>` per April–March financial year (IST), assigned via `select_for_update()` on `InvoiceSequence` inside `transaction.atomic()`. Bills are immutable once issued (`save()`/`delete()` raise `ValidationError`).

## Step 3.2

- GST rate set to `10.00%` total (`5.00%` CGST + `5.00%` SGST) in `RestaurantSettings` per owner confirmation.
- Razorpay integration uses `requests` + Python stdlib `hmac`/`hashlib` rather than adding the `razorpay` SDK (Ponytail: minimal dependencies).
- Client-side Razorpay `handler` only triggers a UI re-fetch (`Verifying payment with server...`); a `Bill` is marked `paid` exclusively via the HMAC-verified webhook or staff counter endpoint.
- Go-live checklist for Razorpay:
  1. Switch Razorpay Dashboard from Test Mode to Live Mode and generate live `RAZORPAY_KEY_ID` + `RAZORPAY_KEY_SECRET`.
  2. Configure webhook URL `https://<domain>/api/v1/payments/razorpay/webhook/` for `payment.captured` and `order.paid` events, and set `RAZORPAY_WEBHOOK_SECRET` in `.env`.
  3. Test one ₹1 live transaction and verify `Bill.status == "paid"` and `TableSession.status == "closed"`.

## Step 3.3

- Background jobs use **RQ (Redis Queue)** (`rq` + `redis`) per user choice, with exponential backoff retries (`[10, 60, 300]` seconds, max 3 retries) and an inline fallback when Redis/RQ is not running in local dev/tests.
- PDF invoices are rendered server-side using `reportlab` (already in `requirements.txt`, zero new PDF dependencies).
- E-bill fallback links use Django's `TimestampSigner` (`EBILL_LINK_EXPIRY_SECONDS=86400` default) so customers can always view/download their PDF even if WhatsApp delivery fails.
- Payment & WhatsApp security review (End of Phase 3): webhook signatures verified with `hmac.compare_digest` (Razorpay `X-Razorpay-Signature`, Meta `X-Hub-Signature-256`); Razorpay payments re-fetched from API when keys are set; `Bill` immutability enforced in `save()`/`delete()`; opt-out (`STOP` or `/api/v1/bills/opt-out/`) strictly blocks future sends.

## Step 4.1

- Custom React admin dashboard lives at `/dashboard/*` (and `/staff/login`) rather than `/admin/*` so it never collides with Django's built-in `/admin/` URLs.
- Staff roles (`owner`, `cashier`, `kitchen`) are stored in `StaffProfile` and mirrored to Django `Group`s; superusers default to `owner`.
- Failed logins lock the account for 15 minutes after 5 consecutive failures, in addition to DRF `10/minute` IP throttling on `POST /api/v1/staff/login/`.

## Step 4.2

- All dashboard analytics (today's KPIs, top/bottom items, category split, peak hours in `Asia/Kolkata`, payment split, and daily/weekly/monthly trends) are computed in SQL via Django ORM aggregations rather than Python loops, backed by composite indexes on `created_at`, `status`, and `paid_at`.
- Charts use plain, accessible inline SVGs paired with semantic HTML data tables (no heavy charting library added, honoring Ponytail and bundle budgets).

## Step 4.3

- Uploaded food photos are validated (<=5 MB, JPEG/PNG/WebP), EXIF-transposed, resized to max 800x800, and converted to WebP (`quality=85`) server-side using Pillow, flipping `image_is_placeholder` to `False`.
- Categories and items use `is_archived` (soft-archive) rather than hard deletion so historical `OrderItem` and `BillLine` references stay intact.
- `MenuAuditLog` records every `price_paise` and `is_available` change across single-item edits, bulk price adjustments, and staff sold-out toggles.

## Step 4.4

- Dedicated `offers` app (`Offer`, `Banner`) keeps promotional scheduling and discount rules separate from `menu` and `billing`; `generate_bill_for_session` automatically applies the highest valid active `Offer` in integer paise when no manual discount is supplied.
- A `Banner` may optionally reference an `Offer`, but a `Banner` alone never alters bill prices.
- End of Phase 4 permissions review: every `/api/v1/admin/*` endpoint enforces `owner` role (or `owner`/`cashier` for history) server-side via `has_staff_role`, returning `403` for unauthorized staff and anonymous users.

## Step 5.1

- Added `SecurityHeadersMiddleware` for CSP, `Referrer-Policy`, `Permissions-Policy`, and `X-Content-Type-Options` directly in Django so headers are enforced even behind simple reverse proxies or local dev.
- Replaced `Math.random()` fallback in `idempotency.ts` with `crypto.getRandomValues` to satisfy SonarQube `typescript:S2245` while still working on non-HTTPS LAN phone testing.

## Step 5.2

- Production reverse proxy uses Caddy 2 (`deploy/Caddyfile`) for zero-config automatic Let's Encrypt TLS, static/media serving, SPA fallback, and unbuffered SSE (`flush_interval -1`), fronting `uvicorn` ASGI (`backend/Dockerfile.prod`).
- Backups use `pg_dump | gzip` + `rclone` off-site sync (`scripts/backup_db.sh`) with 14-day local retention.
- Sentry is opt-in via `SENTRY_DSN` in `.env` with `send_default_pii=False`.
- Hosting choice (Portfolio/Resume): free-tier stack (`render.yaml` for Render Free Docker Web Service + `frontend/vercel.json` for Vercel/Cloudflare Pages + Neon/Supabase free Postgres), while keeping `docker-compose.prod.yml` ready for any future VPS deployment.

## Step 5.3

- Kitchen/counter PWA and offline queue live directly in `kitchen.html` + `static/brand/{manifest.json,sw.js}` (no extra build step), queuing failed POST actions in `localStorage` and syncing on `online`.
- KOT printing uses an 80mm `@media print` stylesheet (`window.print()`) rather than a local ESC/POS agent.
- Updated `.btn.accent` text color to `#2A1F17` on `#D9822B` (~5.1:1) to meet WCAG AA contrast.

## Step 5.4

- Selected **Render (Free Docker Web Service) + Supabase (Free PostgreSQL) + Cloudflare Pages (Free Frontend)** as the zero-cost production/portfolio deployment stack (`docs/go-live-checklist.md`).
- Optional Lemo-Opuscar promo film deferred unless explicitly requested by the owner.
