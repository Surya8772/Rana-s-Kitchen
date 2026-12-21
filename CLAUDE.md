# RANA's Kitchen - agent guidance

This is the RANA's Kitchen QR restaurant system (Phases 1-5). Follow the master
prompt and Ponytail rules (lazy senior dev: smallest complete change, stop at
every step gate, write one git branch per step, update PROGRESS.md and
DECISIONS.md at each gate).

## Repo layout

- `/backend` - Django 5 project (`ranas_kitchen`) + apps (`restaurant`, `menu`)
- `/frontend` - React + Vite + TypeScript customer app
- `/docs` - architecture notes, security reports, runbook
- `docker-compose.yml`, `.env.example`, README.md at root

## Active tooling

- Ponytail (OpenCode plugin, full mode) - review at every gate, audit per phase
- Unslop (OpenCode skill) - apply to every UI screen
- SkillSpector - scanned Ponytail and Unslop before install; reports in
  `/docs/security/`

## Conventions

- Money stored as integer paise; format with Indian digit grouping (`₹1,250`)
- Timestamps in UTC, displayed in Asia/Kolkata
- No emojis, lorem ipsum, or hype copy anywhere
- API versioned under `/api/v1/`
- Every write endpoint: server validation, permission check, rate limit where public
- Query counts asserted on hot endpoints

## Secrets

Nothing secret in the repo. Use `.env`, ship `.env.example`.
