import { test, expect } from "@playwright/test";

test.describe("Auth shell", () => {
  test("login page renders brand and form", async ({ page }) => {
    await page.goto("/login");
    await expect(page.getByRole("heading", { name: "Local NotebookLM" })).toBeVisible();
    await expect(page.getByPlaceholder("Email or username")).toBeVisible();
    await expect(page.getByPlaceholder("Password")).toBeVisible();
    await expect(page.getByRole("button", { name: "Sign in" })).toBeVisible();
    await expect(page.getByRole("link", { name: "Register" })).toBeVisible();
  });

  test("register page shows password rules", async ({ page }) => {
    await page.goto("/register");
    await expect(page.getByRole("heading", { name: "Create account" })).toBeVisible();
    await expect(page.getByText(/Password: 8\+/i)).toBeVisible();
  });

  test("unauthenticated home redirects to login", async ({ page }) => {
    await page.goto("/");
    await page.waitForURL(/\/login/, { timeout: 15_000 });
    await expect(page).toHaveURL(/\/login/);
  });

  test("register validation surfaces API errors for weak password", async ({ page }) => {
    await page.goto("/register");
    await page.getByPlaceholder("Email").fill(`weak${Date.now()}@example.com`);
    await page.getByPlaceholder("Username").fill(`user${Date.now()}`);
    await page.getByPlaceholder("Password").fill("weak");
    await page.getByRole("button", { name: "Register" }).click();
    await expect(page.locator(".error")).toBeVisible({ timeout: 10_000 });
  });

  test("login with bad credentials shows error", async ({ page }) => {
    await page.goto("/login");
    await page.getByPlaceholder("Email or username").fill("nobody@example.com");
    await page.getByPlaceholder("Password").fill("Password1");
    await page.getByRole("button", { name: "Sign in" }).click();
    await expect(page.locator(".error")).toBeVisible({ timeout: 10_000 });
  });
});

test.describe("Authenticated app shell", () => {
  test("register → MFA page → gate before app", async ({ page }) => {
    const stamp = Date.now();
    await page.goto("/register");
    await page.getByPlaceholder("Email").fill(`e2e${stamp}@example.com`);
    await page.getByPlaceholder("Username").fill(`e2e${stamp}`);
    await page.getByPlaceholder("Password").fill("Password1");
    await page.getByRole("button", { name: "Register" }).click();
    await page.waitForURL(/\/mfa/, { timeout: 20_000 });
    await expect(page.getByRole("heading", { name: "Enable MFA" })).toBeVisible();
    await expect(page.getByText(/authenticator/i)).toBeVisible();
  });
});
