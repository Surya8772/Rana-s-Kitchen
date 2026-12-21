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
- 4 commits on branch phase-1/step-1-foundation

Not verified locally: `docker compose up` (Docker not installed on this machine; config written and reviewed)

### Step 1.2: Customer menu experience and cart - NEXT
### Step 1.3: 3D hero, motion, image pipeline - NOT STARTED
