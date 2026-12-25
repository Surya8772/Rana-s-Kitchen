# Owner Guide: Replacing Placeholder Images with Real Food Photos

Every menu item starts with `image_is_placeholder = True` (or an initial photo in `backend/media/food/`). You can replace any item's photo from the **Menu & Pricing Manager** at any time.

## Steps
1. Sign in at `/staff/login` with your **Owner** account.
2. Open **Menu** (`/dashboard/menu`).
3. Find the dish you want to update and click **Edit**.
4. Click **Choose File** and select a **JPEG, PNG, or WebP** photo (up to **5 MB**).
   - The server automatically validates the image, corrects rotation, resizes it to `800×800`, converts it to **WebP**, and sets `image_is_placeholder = False`.
5. Click **Save changes** (or the photo updates immediately on upload).
6. Refresh the customer menu (`/menu`) to verify the new photo.

## Reverting to Placeholder
- In **Edit** for that dish, click **Revert to placeholder** to remove the uploaded photo and restore the typographic placeholder (`image_is_placeholder = True`).
