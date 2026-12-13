import { test, expect, type Page } from "@playwright/test";
import AxeBuilder from "@axe-core/playwright";
import { randomUUID } from "node:crypto";
const register = async (page: Page) => {
  await page.goto("/#register");
  await page.getByLabel("Email address").fill(randomUUID() + "@example.org");
  await page.getByLabel("Password", { exact: true }).fill(randomUUID());
  await page.getByRole("button", { name: "Create account" }).click();
  await expect(page.getByRole("heading", { name: "Overview" })).toBeVisible();
};
const scan = async (page: Page) => {
  const { violations } = await new AxeBuilder({ page })
    .withTags(["wcag2a", "wcag2aa", "wcag21aa", "wcag22aa"])
    .analyze();
  expect(violations.map((v) => [v.id, v.nodes.map((n) => n.target)])).toEqual(
    [],
  );
};
test("watch, alerts, quarantine, builder, report and sign out", async ({
  page,
}) => {
  await page.goto("/");
  await page.screenshot({ path: "test-results/landing.png" });
  await scan(page);
  await register(page);
  await page.getByRole("button", { name: "Add wallet" }).click();
  await page.getByLabel("Wallet name").fill("Isolated wallet");
  await page.getByRole("button", { name: "Start watching" }).click();
  await expect(page.locator("button.tx")).toHaveCount(5, { timeout: 15000 });
  await page.screenshot({ path: "test-results/overview.png", fullPage: true });
  await scan(page);
  await page.locator("button.tx").first().click();
  await page.getByRole("button", { name: "Quarantine output" }).click();
  await page.getByRole("link", { name: "Quarantine", exact: true }).click();
  await expect(page.locator("button.tx")).toHaveCount(1);
  await page.reload();
  await expect(page.locator("button.tx")).toHaveCount(1, { timeout: 10000 });
  await page.locator("button.tx").click();
  await page.getByRole("button", { name: "Release" }).click();
  await expect(page.locator("button.tx")).toHaveCount(0);
  await page.getByRole("link", { name: "Unsigned builder" }).click();
  await page.getByLabel("Amount in satoshis").fill("1250");
  await page.getByLabel("Absolute fee in satoshis").fill("250");
  await page.getByRole("button", { name: "Build unsigned plan" }).click();
  await expect(page.getByLabel("Unsigned PSBT")).toHaveValue(/^cHNidP/);
  await page.getByRole("link", { name: "Alerts", exact: true }).click();
  await expect(page.getByText("Stream connected")).toBeVisible();
  await expect(page.locator(".list")).toHaveCount(8);
  await page.getByRole("link", { name: "Transactions", exact: true }).click();
  await page.locator("button.tx").first().click();
  await page.getByRole("link", { name: "Report", exact: true }).click();
  await page
    .getByLabel("Evidence")
    .fill("Synthetic test evidence for a reviewer.");
  await page.getByRole("button", { name: "Submit report" }).click();
  await expect(page.getByText("pending", { exact: true })).toBeVisible();
  await page.getByRole("link", { name: "Wallets", exact: true }).click();
  await page.getByText("Remove watch").click();
  await page.getByRole("button", { name: "Confirm removal" }).click();
  await expect(
    page.getByRole("heading", { name: "Watch your first address" }),
  ).toBeVisible();
  await page.getByRole("button", { name: "Sign out" }).click();
  await expect(
    page.getByRole("heading", { name: "Welcome back" }),
  ).toBeVisible();
});
test("mobile navigation, input validation and keyboard", async ({ page }) => {
  await page.setViewportSize({ width: 390, height: 844 });
  await page.goto("/");
  await page.screenshot({ path: "test-results/mobile.png" });
  await page.keyboard.press("Tab");
  await expect(page.locator("header .brand")).toBeFocused();
  await register(page);
  await page.getByRole("button", { name: "Open navigation" }).click();
  await page.getByRole("link", { name: "Wallets", exact: true }).click();
  await page.getByRole("button", { name: "Add wallet" }).click();
  await page.getByLabel("Wallet name").fill("Phone");
  await page.getByLabel("Public address").fill("invalid");
  await page.getByRole("button", { name: "Start watching" }).click();
  await expect(page.getByRole("alert")).toContainText("Invalid input");
  await page.keyboard.press("Escape");
  await expect(page.getByRole("dialog")).toHaveCount(0);
  await page.getByRole("button", { name: "Add wallet" }).click();
  await page.getByLabel("Wallet name").fill("Phone");
  await page.getByRole("button", { name: "Start watching" }).click();
  await page.getByText("View outputs").click();
  await expect(page.locator("button.tx")).toHaveCount(8, { timeout: 15000 });
  await page.screenshot({ path: "test-results/phone.png", fullPage: true });
  expect(
    await page.evaluate(() => document.documentElement.scrollWidth),
  ).toBeLessThanOrEqual(390);
  await scan(page);
});
test("API offline state provides retry", async ({ page }) => {
  await page.route("**/api/v1/health", (route) => route.abort());
  await page.goto("/");
  await expect(page.getByRole("alert")).toBeVisible();
  await page.unroute("**/api/v1/health");
  await page.getByRole("button", { name: "Retry" }).click();
  await expect(
    page.getByRole("link", { name: "Start monitoring" }),
  ).toBeVisible();
});
