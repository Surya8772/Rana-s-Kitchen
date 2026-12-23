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
- Kitchen and SSE endpoints return 403 for non-staff and anonymous users. Customers are scoped to their own table session via the existing anas_table_session cookie.
