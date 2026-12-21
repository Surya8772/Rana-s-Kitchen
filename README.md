# RANA's Kitchen

A pure veg family restaurant QR ordering system. Built with Django 5, Django REST
Framework, PostgreSQL, and React + Vite.

## Stack

- Backend: Python 3.12, Django 5, DRF, PostgreSQL
- Frontend: React, Vite, TypeScript, TanStack Query
- Realtime: Django Channels + Redis (Phase 2)
- Repo layout: `/backend`, `/frontend`, `/docs`

## Run locally

1. Copy `.env.example` to `.env` and fill in secrets.
2. Start the stack:
   ```
   docker compose up --build
   ```
3. Backend API: http://localhost:8000
4. Frontend: http://localhost:5173
5. Django admin: http://localhost:8000/admin

## Backend commands

```
cd backend
python manage.py migrate
python manage.py seed_menu       # load the 62-item pure veg menu (idempotent)
python manage.py test            # run the test suite
```

## Frontend

```
cd frontend
npm ci
npm run dev      # dev server
npm run build    # type-check + production build
npm run lint     # eslint
```

## Checks

- ruff + mypy (backend), eslint + tsc (frontend)
- pytest for backend tests
- Playwright end-to-end (from Phase 2)
- SkillSpector security reports in `/docs/security/`
- Ponytail review and audit at every gate

## License

Private project.
