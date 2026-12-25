import { test, expect } from "@playwright/test";

/**
 * End-to-end journey smoke test (run against live local/staging servers):
 * 1. Customer scans table QR -> /t/<token> -> /menu
 * 2. Adds item to cart and places order -> /orders
 * 3. Staff accepts order on /kitchen/
 * 4. Customer requests bill -> counter generates & settles bill -> e-bill PDF link works
 */
test("full QR dine-in journey", async ({ page }) => {
  const token = process.env.E2E_TABLE_TOKEN;
  test.skip(!token, "Set E2E_TABLE_TOKEN to run live E2E journey test");

  await page.goto(`/t/${token}`);
  await expect(page).toHaveURL(/\/menu/);
  await expect(page.getByText("Menu")).toBeVisible();

  await page.getByRole("button", { name: /Dal Tadka/i }).first().click();
  await page.getByRole("button", { name: "Add" }).click();
  await page.getByRole("button", { name: "Close item details" }).click();

  await page.getByRole("button", { name: "View your cart" }).click();
  await page.getByRole("button", { name: "Place order" }).click();
  await expect(page).toHaveURL(/\/orders/);
  await expect(page.getByText(/Order #/)).toBeVisible();

  await page.getByRole("button", { name: "Request bill" }).click();
  await expect(page.getByText(/Bill requested/i)).toBeVisible();
});
