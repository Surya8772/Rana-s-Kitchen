# Privacy and Data Retention Policy (Draft — Confirm with Legal Counsel)

## 1. Data Minimisation
- **Customers:** No account or login is required. Table sessions use a random session cookie (`ranas_table_session`).
- **WhatsApp number:** Collected **only** when the customer enters it at bill request and checks the explicit consent box (`"Send my bill on WhatsApp"`).

## 2. Purpose & Opt-Out
- WhatsApp numbers are used solely to send the PDF e-bill for that visit.
- Customers may opt out at any time via `POST /api/v1/bills/opt-out/` or by replying `STOP` / `UNSUBSCRIBE` on WhatsApp; opt-out blocks all future sends immediately.

## 3. Retention & Deletion
- **Table sessions:** Expire automatically after `default_idle_timeout_minutes` (default 240 minutes) or upon payment settlement.
- **Invoices & accounting records (`Bill`, `Payment`, `CreditNote`):** Retained as required under Indian GST/tax accounting rules (typically 6–8 years).
- **WhatsApp delivery logs & phone numbers:** Purge or anonymise `whatsapp_number` on settled bills older than 90 days (unless required for dispute resolution) via a scheduled cleanup job.

## 4. Indian Data Protection (DPDP Act, 2023) Notes to Confirm
- Confirm whether the restaurant qualifies as a standard Data Fiduciary under the Digital Personal Data Protection Act, 2023.
- Confirm retention timelines for GST invoices vs customer phone numbers with your accountant and legal advisor.
- Ensure a visible privacy notice link is placed in the customer footer once your domain and contact details are finalised.
