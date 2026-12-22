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

### Step 2.2: Order placement - NOT STARTED
