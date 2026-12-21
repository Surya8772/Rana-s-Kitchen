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
