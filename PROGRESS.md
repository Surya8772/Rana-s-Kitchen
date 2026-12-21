# Progress

## Phase 1: Foundation and customer menu

### Step 1.1: Foundation, data, seed, API, plain menu page - IN PROGRESS

Done:
- Monorepo layout: /backend, /frontend, /docs; git branch `phase-1/step-1-foundation`
- Docker Compose (postgres, redis, backend, frontend) + Dockerfiles + .env.example
- Django apps: `restaurant` (singleton RestaurantSettings) and `menu` (Category, MenuItem)
- DB check constraint: price_paise > 0 (PositiveIntegerField)
- Idempotent `manage.py seed_menu` loading all 62 items (Section 5)
- GET /api/v1/restaurant/ and GET /api/v1/menu/ (categories + nested available items, 2 queries)
- Frontend: design tokens (CSS variables), app shell (Header, Footer with empty contact slots), plain Menu page with loading/empty/error states, TanStack Query
- Backend tests: constraints, seed idempotency, API shape, query count

Next:
- Install frontend dependencies and run lint/build
- Run backend tests
- Verify docker compose up
- Write gate report, commit, move to next step on instruction

### Step 1.2: Customer menu experience and cart - NOT STARTED
### Step 1.3: 3D hero, motion, image pipeline - NOT STARTED
