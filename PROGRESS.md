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
### Step 1.3: 3D hero, motion, image pipeline - NOT STARTED
