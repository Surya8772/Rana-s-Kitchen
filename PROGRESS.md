# Progress

## Phase 1: Foundation and customer menu

### Step 1.1: Foundation, data, seed, API, plain menu page - DONE

Done:
- Monorepo layout: /backend, /frontend, /docs; git branch `phase-1/step-1-foundation`
- Docker Compose (postgres, redis, backend, frontend) + Dockerfiles + .env.example
- Django apps: `restaurant` (singleton RestaurantSettings) and `menu` (Category, MenuItem)
- DB check constraint: price_paise > 0 (PositiveIntegerField + CheckConstraint)
- Idempotent `manage.py seed_menu` loading all 62 items (Section 5)
- GET /api/v1/restaurant/ and GET /api/v1/menu/ (categories + nested available items, 2 queries)
- Frontend: design tokens (CSS variables), app shell (Header, Footer with empty contact slots), plain Menu page with loading/empty/error states, TanStack Query
- Backend tests: constraints, seed idempotency, API shape, query count (6/6 pass)
- Frontend checks: eslint, tsc, vite build all green (menu JS gzip 58.54 kB)
- Lint: ruff + mypy (backend) green; eslint + tsc (frontend) green
- Tooling scanned & installed: SkillSpector reports saved; Ponytail plugin active; Unslop skill registered
- 5 commits on branch phase-1/step-1-foundation

`docker compose up --build` VERIFIED: all 4 containers healthy (postgres, redis, backend, frontend); migrations applied; 62 items seeded; API returns correct data at http://localhost:8000/api/v1/menu/; frontend at http://localhost:5173.

### Step 1.2: Customer menu experience and cart - DONE

Done:
- Zustand cart store (`src/store/cart.ts`): lines store menuItemId + quantity only (never trusted prices); sessionStorage persist with safe in-memory fallback for private/disabled storage
- Category tabs, search, Jain-friendly and spice (≤1) filters
- Item bottom sheet (description, quantity −/+, optional note, sold-out disabled)
- Persistent cart bar (count + total computed from API prices) + cart drawer (line edits, remove, clear, line totals)
- MenuItemCard tappable with keyboard (Enter/Space) and aria labels
- "No matching items" empty state; sold-out items not addable
- Cart unit tests (4) in vitest; all frontend checks green (lint, tsc, test, build; JS gzip 61.97 kB)

Deferred to Phase 2 gate per master prompt: Playwright keyboard/screen-reader pass, 360px check, Lighthouse (Playwright "once Phase 2 exists").

4 commits pending for Step 1.2 code.
### Step 1.3: 3D hero, motion, image pipeline - DONE

Done:
- Hero3D: lazy-loaded react-three-fiber hero (separate chunk, 226.38 kB gzip), static CSS fallback (HeroStatic), prefers-reduced-motion and low-end device detection (≤4 cores / ≤4 GB RAM)
- Hero3DInner: slowly rotating plated dish (plate + food mound), OrbitControls autoRotate
- CardTilt: CSS 3D transform tilt on hover/touch, respects prefers-reduced-motion
- FoodImage: srcset (400w/800w), lazy loading, decoding=async, typographic placeholder when image_is_placeholder=True
- MenuItemCard: now uses FoodImage + CardTilt
- PopularDishes: strip of 4 available items with CardTilt + FoodImage
- OfferBanner: dark banner slot (static content, wired to real banners in Step 4.4)
- Menu page: Hero3D + OfferBanner + PopularDishes at top, framer-motion page transition, shared-element item sheet (AnimatePresence), cart pulse animation on add
- docs/image-briefs.md: 62 consistent prompts (top-down, cream ceramic plate, warm off-white, soft top-left light, no text/logos/people)
- /frontend/public/food/ directory ready for <slug>.webp images
- All checks green: eslint, tsc, vitest 4/4, vite build (main bundle 101.95 kB gzip < 250 KB budget)
- No emojis in repo

Not verified locally: Playwright keyboard/screen-reader pass, 360px check, Lighthouse (deferred to Phase 2 gate)

6 commits pending for Step 1.3 code + progress update.

### Step 2.1: Tables, QR codes, table sessions - DONE

Done:
- Backend: `tables` app with `Table` (number 1-8, label, qr_token, active) and `TableSession` (status open/closed, optional 4-digit PIN, idle timeout default 4 hours)
- 8 tables seeded via `manage.py seed_tables` (idempotent)
- Token: `secrets.token_urlsafe(32)`, unique, non-sequential, rotatable by owner
- QR URL: `https://<domain>/t/<token>` (domain from `SITE_DOMAIN` env)
- API: `GET /api/v1/tables/validate/<token>/`, `POST /api/v1/sessions/`, `GET /api/v1/sessions/me/`, `POST /api/v1/sessions/close/`
- Session cookie: `ranas_table_session`, HttpOnly, Secure (prod), SameSite=Lax
- Rate limiting on session creation (30/minute)
- Invalid/rotated tokens return friendly "ask staff for help" error
- `manage.py generate_qr_sheets` prints A6 table-tent PDF per table (restaurant name, table number, "Scan to order", QR code)
- Frontend: react-router routes (`/t/:token` → TableEntry, `/menu` → Menu), TableBadge shows "Table N" persistently, session store (Zustand)
- Tests: 11 table tests (token entropy/uniqueness, session expiry, cross-table isolation, token rotation) — all pass
- Full backend suite: 17/17 pass; ruff + mypy clean
- docker compose up --build VERIFIED (Step 1.3)
- `/health` endpoint added — returns `{"status":"ok"}` with 200; resolves the `/health` 404s seen in runserver logs
- Root `/` returns a JSON index of endpoints instead of 404
- QR codes now encode `SITE_URL` (env), not a hardcoded `https://localhost` — set it to the LAN IP so phone cameras can open the menu; `generate_qr_sheets` prints the encoded URL per table
- Frontend session survives refresh (rehydrated from cookie via `/api/v1/sessions/me/`); Vite dev server listens on all interfaces with `changeOrigin` for phone testing

### Step 2.2: Order placement - DONE

Done:
- Backend `orders` app:
  - `Order` (table_session FK, status `placed`, `idempotency_key`, `total_paise`, created_at) with unique `(table_session, idempotency_key)` and `total_paise > 0` DB constraints
  - `OrderItem` (menu_item FK nullable, snapshotted `name` + `price_paise`, `quantity`) with positive quantity/price DB constraints; `line_total_paise` computed
- API (all require an open table session cookie from Step 2.1; closed/expired session → 403):
  - `POST /api/v1/orders/` — body `{items: [{menu_item_id, quantity}]}`, header `Idempotency-Key` (required, max 64 chars). Server re-prices from DB, rejects unknown/unavailable items, merges duplicate lines, caps 20 per item and 50 lines, snapshots name/price, returns 201. Same key again → 200 with the same order (race-safe via IntegrityError fallback). Rate-limited to 10/min (POST only).
  - `GET /api/v1/orders/` — only this session's orders, newest first, items prefetched
  - `GET /api/v1/orders/<id>/` — 404 if the order belongs to another table session
- Shared `tables/sessions.py` (`get_session`, `get_open_session`): safely ignores non-numeric cookie values (previously could raise 500); idle-expired sessions get closed on lookup
- Frontend:
  - `CartDrawer` "Place order" button → sends `{menu_item_id, quantity}` only, with an `Idempotency-Key` (crypto.randomUUID, with fallback for non-secure LAN http contexts); key reused on retry, cleared on success; clears cart, refreshes orders, navigates to `/orders`; shows server error text on failure
  - `/orders` "Your orders" page: each order's items, quantities, line totals, order total, status, time in Asia/Kolkata; loading / error / empty states; link back to menu
  - Header shows an "Orders" link when a table session is active
  - API layer now typed (`MenuCategory[]`, `Order[]`, `Restaurant`) and propagates the server's `error` message
- Tests: 15 new order tests (server pricing, client-supplied price ignored, price/name snapshot after menu price change, duplicate-line merge, idempotent retry, distinct keys, missing key, unavailable item, unknown item, bad payloads, session required, garbage cookie, closed session, per-table list isolation, cross-table detail 404) — all pass
- Full backend suite: 32/32 pass; ruff + mypy clean (45 files)
- Frontend: eslint, tsc, 6/6 vitest, build green (main 117.47 kB gzip, 3D chunk separate)
- End-to-end HTTP smoke test on a temp server + temp DB: no-session order 403, validate 200, session 200, place 201 (total 30000 = 2 × 15000), same-key retry 200 same id, list count 1, detail 200, unknown item 400

### Step 2.3: Kitchen queue, order status transitions, realtime - DONE

Done:
- Backend `orders` app:
  - `Order` status expanded: `placed` → `preparing` → `ready` → `served`, plus `cancelled`
  - `updated_at` on Order for change detection
- API:
  - `POST /api/v1/orders/<id>/status/` — staff-only status transitions, validates against allowed choices, 403 for non-staff, 400 for invalid status
  - `GET /api/v1/orders/stream/` — Server-Sent Events endpoint, pushes full order list on any change (long-polls `updated_at` every 3s); staff-only, 403 otherwise
  - `GET /kitchen/` — server-rendered kitchen dashboard (Django TemplateView), staff-only, shows orders grouped by status with transition buttons, SSE live updates, brand-styled (logo, paper/ink/turmeric/leaf palette)
- Access control: kitchen dashboard, status transitions, and SSE stream all require `is_staff`; customers and anonymous users get 403
- Frontend:
  - `/orders` "Your orders" page now connects to the SSE stream; shows live connection status indicator; auto-refreshes orders when kitchen changes status
- Tests: 13 new tests (staff/customer/anonymous access control, status transitions, invalid status, kitchen access, stream content type) — 44/44 backend tests pass
- ruff + mypy clean (46 files); frontend eslint, tsc, vitest, build all green

### Step 2.4: Operational polish - DONE

Done:
- Backend `orders` & `menu` apps:
  - `Order.note`, `OrderItem.note`, `Order.cancel_reason`, `OrderEvent` (audit log of who changed what, when), and `WaiterCall` (table waiter alerts) + migration `0004`
  - `POST /api/v1/tables/call-waiter/` (open session required, rate-limited 3/minute per table session)
  - `GET /api/v1/counter/alerts/` and `POST /api/v1/counter/alerts/<id>/ack/` (staff-only)
  - `POST /api/v1/menu/items/<id>/availability/` (staff-only sold-out/available toggle)
  - `POST /api/v1/orders/<id>/cancel/` (customer cancel allowed only while `placed`)
  - Staff `POST /api/v1/orders/<id>/status/` now enforces valid status transitions, requires `reason` when cancelling, and records `OrderEvent`
- Kitchen board (`kitchen.html`):
  - Waiter call alerts banner with live SSE updates and one-tap Acknowledge
  - Collapsible menu availability (sold-out toggle) panel
  - Order notes, item notes, cancel reasons, and expandable event log on tickets
  - Fixed `setStatus` scope, rupee formatting, HTML escaping, and SSE auto-reconnect
- Customer UI:
  - `Header`: "Call waiter" button for active table sessions
  - `ItemSheet` & `CartDrawer`: item-level and order-level notes wired to `useCartStore` and `POST /api/v1/orders/`
  - `Orders`: displays notes, cancel reason, and "Cancel order" button when `placed`; SSE auto-reconnects
  - `Menu`: 15s refetch interval so sold-out toggles reflect automatically
  - Fixed `cart.ts` `partialize`, `Menu.tsx` mild filter (`<=1`) and empty state
- Tests & checks: 53/53 backend tests pass, `ruff check .` clean, frontend `eslint`, `vitest` (9/9), and `tsc && vite build` green

### Phase 3, Step 3.1: Bill generation and invoice numbering - DONE

Done:
- `restaurant`: added `gst_inclusive` boolean to `RestaurantSettings` (migration `0002`)
- `billing` app (`InvoiceSequence`, `BillRequest`, `Bill`, `BillLine`, `CreditNote`, migration `0001`):
  - Gapless sequential invoice numbers per Indian financial year (`RK-YYYY-YY-NNNN`, April–March) assigned inside `transaction.atomic()` with `select_for_update()` row locking
  - Immutable `Bill` (`save()` and `delete()` raise `ValidationError` on edits/deletes); `CreditNote` model for corrections
  - Server-side paise-level computation (`subtotal`, `discount` hook, configurable GST inclusive/exclusive with `CGST`/`SGST` split, half-up round-off to nearest ₹1)
  - Restaurant header snapshot on each bill (`name`, `address`, `phone`, `email`, `gst_number`, `fssai_number`)
- APIs:
  - `POST /api/v1/bills/request/` (customer, open session, rate-limited 5/min, idempotent) — blocks further `POST /api/v1/orders/` until reopened
  - `GET /api/v1/bills/current/` (customer) and `GET /api/v1/bills/<id>/` (staff or owning session)
  - `POST /api/v1/counter/bills/generate/` and `POST /api/v1/counter/sessions/<id>/reopen/` (staff-only)
  - `order_stream` pushes `bill_requests` and triggers live updates on bill/request changes
- UI:
  - Customer `Orders.tsx`: **Request bill** button, "Bill requested" paused-ordering banner, and itemized Tax Invoice view
  - Staff `kitchen.html`: live bill requests bar with **Generate bill** and **Reopen ordering** buttons
- Tests & checks: 58/58 backend tests pass, `ruff check .` clean, frontend `eslint`, `vitest` (9/9), and `tsc && vite build` green

### Phase 3, Step 3.2: Payments - DONE

Done:
- GST updated to `10.00%` total (`5.00%` CGST + `5.00%` SGST) in `RestaurantSettings` on `dev.sqlite3` and as default fallback in `billing/services.py`
- `Payment` model (`billing/models.py`, migration `0002_payment`) supporting `razorpay`, `cash`, and `upi_counter` with `unique_paid_payment_per_bill` DB constraint
- Razorpay Orders API + HMAC-SHA256 webhook verification (`POST /api/v1/bills/<id>/pay/razorpay/`, `POST /api/v1/payments/razorpay/webhook/`), re-fetching payment status from Razorpay API when keys are configured, idempotent on replay
- Counter payment (`POST /api/v1/counter/bills/<id>/pay/`) for `cash` or `upi_counter` (staff-only)
- Settlement atomically marks the bill `paid`, updates non-cancelled orders to `payment_status=paid`, closes the `TableSession`, and pushes a realtime `paid_event` on `order_stream`
- UI: customer `Orders.tsx` shows `CGST (5.00%)` / `SGST (5.00%)`, "Pay online (UPI / Card)" Razorpay Checkout button, and "Paid" status; `kitchen.html` shows unpaid bills with "Mark Paid (Cash)" / "Mark Paid (UPI)" and live "Paid" banner
- `.env.example` updated with `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`
- Tests & checks: 62/62 backend tests pass, `ruff check .` clean, frontend `eslint`, `vitest` (9/9), and `tsc && vite build` green

### Phase 3, Step 3.3: PDF e-bill and WhatsApp delivery - DONE

Done:
- `BillRequest` & `Bill` store optional `whatsapp_number` (validated/normalized Indian mobile `+91XXXXXXXXXX`), `whatsapp_consent`, and `whatsapp_opt_out`
- `WhatsAppDelivery` model (`billing/models.py`, migration `0003`) tracking status (`queued`, `sent`, `delivered`, `read`, `failed`, `opted_out`), `attempt_count`, `provider_message_id`, `last_error`
- Server-side `reportlab` PDF invoice generator (`billing/pdf.py`)
- Signed, expiring e-bill link (`TimestampSigner`, 24h default) at `GET /api/v1/bills/public/<token>/?download=1` (`410 Gone` when expired)
- WhatsApp Business Cloud API template sender (`billing/whatsapp.py`, mock/sandbox mode when credentials empty) + RQ worker (`billing/tasks.py`, exponential backoff `[10, 60, 300]`, `docker-compose.yml` `worker` service)
- Webhooks (`GET/POST /api/v1/webhooks/whatsapp/`), counter resend/number update (`POST /api/v1/counter/bills/<id>/resend-whatsapp/`), and opt-out (`POST /api/v1/bills/opt-out/` + `STOP` reply)
- Customer `Orders.tsx`: WhatsApp number input + explicit consent checkbox on bill request, plus fallback "Download PDF e-bill" link
- `docs/whatsapp-setup.md` with Meta Cloud API setup & approved template text
- Tests & checks: 65/65 backend tests pass, `ruff check .` clean, frontend `eslint`, `vitest` (9/9), and `tsc && vite build` green

### Phase 4, Step 4.1: Admin shell, auth, roles, settings - DONE

Done:
- `staff` app (`StaffProfile` with `owner`, `cashier`, `kitchen` roles, `must_change_password`, `failed_login_attempts`, `locked_until`, migration `0001`) + synced Django Groups
- `restaurant`: added `default_idle_timeout_minutes` and `table_pin_enabled` to `RestaurantSettings` (migration `0003`); relaxed `Table.number` max to 50 (migration `0002`)
- Auth & security endpoints:
  - `POST /api/v1/staff/login/` (rate-limited 10/min, locks account for 15 min after 5 failed attempts)
  - `POST /api/v1/staff/logout/`, `GET /api/v1/staff/me/`, `POST /api/v1/staff/change-password/`
  - `GET/POST /api/v1/admin/staff/`, `PATCH /api/v1/admin/staff/<id>/` (owner-only, forced password change on create/reset, self-demote/disable blocked)
  - `GET/PATCH /api/v1/admin/settings/` (owner-only, updates restaurant info, GST, idle timeout, table PIN toggle, and active `table_count`)
  - Role checks enforced on counter billing endpoints (`owner` or `cashier` only)
- Frontend admin route group (`/staff/login`, `/dashboard`, `/dashboard/settings`, `/dashboard/staff`) with role-gated nav and forced password change gate
- Tests & checks: 69/69 backend tests pass, `ruff check .` clean, frontend `eslint`, `vitest` (9/9), and `tsc && vite build` green

### Phase 4, Step 4.2: Full history and analytics - DONE

Done:
- Added DB indexes on `Order`, `Bill`, and `Payment` (`orders.0005`, `billing.0004`) for fast SQL aggregations over years of data
- SQL analytics engine (`backend/staff/analytics.py`, `GET /api/v1/admin/analytics/?period=daily|weekly|monthly`, owner-only):
  - Today's revenue, order count, bill count, average bill
  - Top/bottom items, revenue by category, peak hours (IST), payment-method split, and daily/weekly/monthly trends
- Paginated history & CSV export (`backend/staff/history_views.py`, `GET /api/v1/admin/history/{orders,bills,payments,sessions}/`):
  - Filters: `date_from`, `date_to`, `table`, `status`, `method`, `min_amount`, `max_amount`, `q` (invoice/order search)
  - Drill-down endpoints (`/api/v1/admin/history/orders/<id>/`, `/api/v1/admin/history/bills/<id>/`) with event log
  - `?export=csv` downloads filtered CSV
- Frontend Admin UI (`AdminAnalytics.tsx` at `/dashboard`, `AdminHistory.tsx` at `/dashboard/history`):
  - KPI cards, plain accessible SVG bar chart + companion data table, category/payment/item/peak-hour tables, filterable paginated history, drill-down panel, and CSV export
- Tests & checks: 71/71 backend tests pass, `ruff check .` clean, frontend `eslint`, `vitest` (9/9), and `tsc && vite build` green

### Phase 4, Step 4.3: Menu and pricing manager - DONE

Done:
- `menu`: added `is_archived` on `Category` & `MenuItem`, plus `MenuAuditLog` (who, old, new, when) via migration `0002`
- Public `GET /api/v1/menu/` and `POST /api/v1/orders/` exclude archived categories and items
- `menu/images.py`: validates size (<=5 MB) and format (`JPEG`/`PNG`/`WEBP`), resizes to max `800x800`, converts to WebP, flips `image_is_placeholder = False`, with one-click revert to placeholder
- Owner-only admin menu endpoints (`menu/admin_views.py`):
  - `GET /api/v1/admin/menu/`, `POST/PATCH /api/v1/admin/menu/categories/`, `POST/PATCH /api/v1/admin/menu/items/`
  - `POST /api/v1/admin/menu/items/bulk-price/` (percentage adjust with preview & apply)
  - `POST /api/v1/admin/menu/items/reorder/` (drag-to-reorder)
  - `POST /api/v1/admin/menu/items/<id>/image/` and `revert-image/`
- `AdminMenu.tsx` (`/dashboard/menu`): create/edit/archive categories & items, price-change confirmation, bulk price preview/apply, drag-to-reorder, image upload/revert, and audit log table
- Tests & checks: 74/74 backend tests pass, `ruff check .` clean, frontend `eslint`, `vitest` (9/9), and `tsc && vite build` green

### Phase 4, Step 4.4: Banners and offers studio - DONE

Done:
- `offers` app (`Offer`, `Banner`, migration `0001_initial`):
  - `Banner` supports title, subtitle, discount label, image/typographic layout, 4 design-system theme variants (`ink`, `leaf`, `turmeric`, `clay`), CTA target (`none`, `item`, `category`), priority, start/end schedule, active toggle, and computed states (`draft`, `scheduled`, `live`, `expired`)
  - `Offer` supports percentage or flat paise discounts, `min_order_paise`, validity window, and optional item/category scoping
- Server-side offer math (`offers/services.py`) wired into `generate_bill_for_session` (`billing/services.py`): applies the best valid active offer in integer paise; expired offers and offer-less banners never alter prices
- Public `GET /api/v1/banners/` + owner-only `/api/v1/admin/banners/` and `/api/v1/admin/offers/`
- Frontend:
  - `OfferBanner.tsx` supports all 4 theme variants, discount badge, optional image, and CTA
  - `Menu.tsx` fetches live banners and wires category/item CTAs
  - `AdminBanners.tsx` (`/dashboard/banners`) with 360px live phone preview using `<OfferBanner />`, scheduling, priority, and offer rules manager
- Tests & checks: 76/76 backend tests pass, `ruff check .` clean, frontend `eslint`, `vitest` (9/9), and `tsc && vite build` green

### Phase 5, Step 5.1: Testing and security - DONE

Done:
- Security scans & audits:
  - SonarQube Cloud (`Surya8772_Rana-s-Kitchen`) + `sonar analyze secrets`: 0 secrets, 0 hotspots; fixed `python:S3752` (`@require_GET` on `kitchen_dashboard` & `order_stream`), `typescript:S2245` (`crypto.getRandomValues` in `idempotency.ts`), and `docker:S6470`/`docker:S6471` (`.dockerignore` + non-root `USER` in Dockerfiles)
  - `npm audit --omit=dev`: 0 vulnerabilities
- OWASP hardening:
  - `SecurityHeadersMiddleware` (`Content-Security-Policy`, `Referrer-Policy`, `Permissions-Policy`, `X-Content-Type-Options`)
  - Production HTTPS cookie & HSTS flags in `settings.py` when `DEBUG=False`
- Resilience, load & E2E tests:
  - `tests_security_resilience.py`: security headers, disguised upload rejection, Redis outage resilience during payment settlement, and 8-table / 24-order burst test
  - `frontend/e2e/full-journey.spec.ts`: Playwright E2E journey spec
- Docs: `docs/privacy-and-retention.md` (with Indian DPDP Act notes) and `docs/security/step-5-1-security-report.md`
- Tests & checks: 80/80 backend tests pass, `ruff check .` clean, frontend `eslint`, `vitest` (9/9), and `tsc && vite build` green

### Phase 5, Step 5.2: Deployment, backups, monitoring - DONE

Done:
- Production Docker setup (`docker-compose.prod.yml`, `backend/Dockerfile.prod` with `uvicorn` ASGI + `whitenoise` + `collectstatic` + `/health/` check + non-root user, `frontend/Dockerfile.prod` multi-stage build, `deploy/Caddyfile` with automatic Let's Encrypt TLS & SSE `flush_interval -1`)
- Monitoring & logging (`settings.py`): optional `SENTRY_DSN` integration (`traces_sample_rate=0.1`, PII disabled) and structured stdout logging
- Automated nightly backups & restore (`scripts/backup_db.sh` with `pg_dump` + `rclone` off-site sync, `scripts/restore_db.sh`), with tested local backup/restore round-trip (`MenuItems: 62, Tables: 8`)
- Operations runbook (`docs/runbook.md`): blank kitchen screen, failed Razorpay webhooks, failed WhatsApp sends, uptime monitoring, restore procedure, and free-tier portfolio hosting guide
- Free-tier portfolio hosting config: `render.yaml` (Render Free Docker Web Service), `frontend/vercel.json` (Vercel SPA routing), `VITE_API_URL` & `CSRF_TRUSTED_ORIGINS` env support
- Tests & checks: 80/80 backend tests pass, `ruff check .` clean, frontend `eslint`, `vitest` (9/9), and `tsc && vite build` green

### Phase 5, Step 5.3: Counter and kitchen operations - DONE

Done:
- Kitchen & counter PWA (`backend/static/brand/manifest.json`, `sw.js`, registered in `kitchen.html`) + offline-tolerant action queue (`localStorage` `rk_offline_queue`, offline banner, auto-flush on `online` + manual **Sync now**)
- 80mm thermal KOT print stylesheet (`@page { size: 80mm auto; margin: 4mm; }`, `#kot-print-area`, **Print KOT** button on every ticket)
- Hindi (`hi`) & English (`en`) customer UI (`frontend/src/lib/i18n.ts`, `हिन्दी / EN` toggle in `Header.tsx`, Devanagari font fallbacks in `index.css`, `i18n.test.ts`)
- Accessibility audit across all 4 surfaces (`docs/accessibility-audit.md`), including `.btn.accent` contrast fix (`#2A1F17` on `#D9822B` for WCAG AA)
- Tests & checks: 80/80 backend tests pass, `ruff check .` clean, frontend `eslint`, `vitest` (10/10), and `tsc && vite build` green

### Phase 5, Step 5.4: Go-live and handover - DONE

Done:
- Go-live checklist tailored for **Render + Supabase + Cloudflare Pages** (`docs/go-live-checklist.md`)
- Staff quick-start guides in English and Hindi (`docs/staff-guides/kitchen-guide.md`, `counter-guide.md`, `owner-guide.md`)
- Owner photo replacement guide (`docs/owner-photo-guide.md`)
- Final security, Ponytail, test, and accessibility audit report (`docs/security/final-phase-5-audit.md`)
- Final verification: `sonar analyze secrets` (0 secrets), `npm audit` (0 vulnerabilities), 80/80 backend tests, `ruff check .` clean, frontend `eslint`, `vitest` (10/10), and `tsc && vite build` green

## PROJECT COMPLETE (PHASES 1 TO 5)
