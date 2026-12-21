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
