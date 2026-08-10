const { chromium } = require("playwright");
const path = require("path");
const crypto = require("crypto");
const fs = require("fs");

const BASE = process.env.PLAYWRIGHT_BASE_URL || "http://localhost:3100";
const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:3101";
const OUT = path.resolve(__dirname, "../../../docs/images");

function totpFromBase32(secret) {
  const alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";
  const cleaned = secret.replace(/=+$/g, "").toUpperCase().replace(/[^A-Z2-7]/g, "");
  let bits = "";
  for (const c of cleaned) bits += alphabet.indexOf(c).toString(2).padStart(5, "0");
  const bytes = [];
  for (let i = 0; i + 8 <= bits.length; i += 8) bytes.push(parseInt(bits.slice(i, i + 8), 2));
  const key = Buffer.from(bytes);
  const counter = Math.floor(Date.now() / 1000 / 30);
  const buf = Buffer.alloc(8);
  buf.writeUInt32BE(Math.floor(counter / 0x100000000), 0);
  buf.writeUInt32BE(counter & 0xffffffff, 4);
  const hmac = crypto.createHmac("sha1", key).update(buf).digest();
  const offset = hmac[hmac.length - 1] & 0xf;
  const code =
    ((hmac[offset] & 0x7f) << 24) |
    ((hmac[offset + 1] & 0xff) << 16) |
    ((hmac[offset + 2] & 0xff) << 8) |
    (hmac[offset + 3] & 0xff);
  return String(code % 1_000_000).padStart(6, "0");
}

(async () => {
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch({ channel: "chrome", headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 900 } });

  await page.goto(`${BASE}/login`, { waitUntil: "networkidle" });
  await page.screenshot({ path: path.join(OUT, "01-login.png"), fullPage: true });

  await page.goto(`${BASE}/register`, { waitUntil: "networkidle" });
  await page.screenshot({ path: path.join(OUT, "02-register.png"), fullPage: true });

  const stamp = Date.now();
  const email = `docs${stamp}@example.com`;
  const username = `docs${stamp}`;

  await page.getByPlaceholder("Email").fill(email);
  await page.getByPlaceholder("Username").fill(username);
  await page.getByPlaceholder("Password").fill("Password1");
  await page.getByRole("button", { name: "Register" }).click();
  await page.waitForURL(/\/mfa/, { timeout: 20000 });
  await page.waitForTimeout(1500);
  await page.screenshot({ path: path.join(OUT, "03-mfa.png"), fullPage: true });

  const cookies = await page.context().cookies();
  const cookieHeader = cookies.map((c) => `${c.name}=${c.value}`).join("; ");
  const startRes = await fetch(`${API}/api/auth/mfa/start`, {
    method: "POST",
    headers: { Cookie: cookieHeader },
  });
  const { secret } = await startRes.json();
  await fetch(`${API}/api/auth/mfa/verify`, {
    method: "POST",
    headers: { "Content-Type": "application/json", Cookie: cookieHeader },
    body: JSON.stringify({ code: totpFromBase32(secret), secret }),
  });

  await page.goto(`${BASE}/app`, { waitUntil: "networkidle" });
  await page.waitForTimeout(1200);
  await page.screenshot({ path: path.join(OUT, "04-app-empty.png"), fullPage: true });

  page.once("dialog", async (dialog) => {
    await dialog.accept("Research Notes");
  });
  await page.getByRole("button", { name: "+" }).first().click();
  await page.waitForTimeout(1500);

  await page.locator("aside").getByRole("button", { name: "+" }).nth(1).click();
  await page.waitForTimeout(800);
  await page.screenshot({ path: path.join(OUT, "05-app-workspace.png"), fullPage: true });

  await page.getByRole("button", { name: "Jobs" }).click();
  await page.waitForTimeout(500);
  await page.screenshot({ path: path.join(OUT, "06-jobs-drawer.png"), fullPage: true });

  await browser.close();
  console.log("screenshots_ok", OUT);
})().catch((e) => {
  console.error(e);
  process.exit(1);
});
