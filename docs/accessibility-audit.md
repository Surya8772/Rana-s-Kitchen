# Accessibility Audit — All Four Surfaces

**Date:** 2026-12-26  
**Standard:** WCAG 2.1 AA

## 1. Customer Menu (`/menu`, `/t/:token`)
- **Landmarks & Headings:** `<header>`, `<main>`, `<footer>`, single `<h1>`, semantic `<section>`/`<article>` cards.
- **Keyboard & Focus:** `MenuItemCard` and `PopularDishes` cards have `role="button"`, `tabIndex={0}`, `Enter`/`Space` handlers, and `focus-visible` outlines (`2px solid #D9822B`).
- **Touch Targets & Mobile:** `.btn` height `44px`, works cleanly at `360px` width; `TableBadge` positioned at bottom-left opposite `CartBar`.
- **Contrast Fix Applied:** Updated `.btn.accent` text from `#FFFFFF` on `#D9822B` (~2.9:1) to `#2A1F17` on `#D9822B` (~5.1:1 WCAG AA).
- **Motion & Language:** Honors `prefers-reduced-motion` (disables 3D hero and card tilt); supports English (`en`) and Hindi (`hi`) with `document.documentElement.lang` updated dynamically and Devanagari font fallbacks.

## 2. Customer Orders & Bill (`/orders`)
- **Live Regions:** SSE connection status, waiter call feedback, and bill request errors use `role="status"` / `role="alert"`.
- **Forms:** WhatsApp number input has explicit `<label htmlFor="whatsapp-number">` and explicit consent checkbox.

## 3. Kitchen & Counter Board (`/kitchen/`)
- **Readability:** High-contrast cards (`#2A1F17` on `#FFFDF8`/`#FAF3E8`), status badges never rely on color alone (always include text labels: `Placed`, `Preparing`, `Ready`, `Served`, `Cancelled`).
- **Offline Banner:** Uses `role="status"` and a high-contrast dark banner (`#2A1F17` / `#FAF3E8`) with manual **Sync now** button.
- **Printing:** 80mm thermal KOT stylesheet isolates `#kot-print-area` cleanly in black-on-white.

## 4. Owner Admin Dashboard (`/staff/login`, `/dashboard/*`)
- **Navigation:** `<nav aria-label="Admin navigation">` with role-gated links.
- **Charts & Tables:** `AdminAnalyticsPage` SVG bar chart includes `role="img"` + `aria-label` and a full companion HTML `<table>` for screen readers.
- **Forms:** All inputs have associated `<label>` or `aria-label` attributes and `role="alert"` error messages.
