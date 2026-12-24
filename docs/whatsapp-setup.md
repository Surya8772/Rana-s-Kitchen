# WhatsApp Business Cloud API Setup (RANA's Kitchen)

Until live credentials are added to `.env`, the backend uses a safe mock/sandbox sender that logs payloads and marks deliveries as `sent` with a `mock_wamid_*` ID.

## 1. Meta Business & App Setup

1. Create or open a Meta Business Portfolio and a Meta Developer App (type: **Business**).
2. Add the **WhatsApp** product to the app and link your restaurant's dedicated phone number.
3. Generate a permanent **System User Access Token** with `whatsapp_business_messaging` and `whatsapp_business_management` permissions.
4. Note your **Phone Number ID**, **App Secret**, and choose a random **Webhook Verify Token**.

## 2. Approved Utility Template

Submit the following utility template in **WhatsApp Manager > Message Templates**:

- **Template name:** `ranas_kitchen_ebill`
- **Category:** Utility
- **Language:** English (`en`)
- **Header:** Document (PDF)
- **Body:**
  > Thank you for dining at {{1}}. Your invoice {{2}} for {{3}} is attached as a PDF. Reply STOP to opt out of future messages.
- **Example values:**
  - `{{1}}`: `RANA's Kitchen`
  - `{{2}}`: `RK-2026-27-0001`
  - `{{3}}`: `Rs. 273.00`

## 3. Webhook Configuration

In **WhatsApp > Configuration > Webhook**:

- **Callback URL:** `https://<your-domain>/api/v1/webhooks/whatsapp/`
- **Verify Token:** matches `WHATSAPP_VERIFY_TOKEN` in `.env`
- **Subscribed fields:** `messages` (covers delivery statuses `sent`/`delivered`/`read`/`failed` and incoming `STOP` opt-outs).

## 4. Environment Variables (`.env`)

```env
WHATSAPP_ACCESS_TOKEN=EAA...
WHATSAPP_PHONE_NUMBER_ID=123456789012345
WHATSAPP_VERIFY_TOKEN=your-verify-token
WHATSAPP_APP_SECRET=your-meta-app-secret
WHATSAPP_TEMPLATE_NAME=ranas_kitchen_ebill
EBILL_LINK_EXPIRY_SECONDS=86400
```
