import { test, expect, APIRequestContext } from "@playwright/test";
import { createHmac } from "crypto";

const API = process.env.NEXT_PUBLIC_API_URL || "http://localhost:3101";

/** Minimal TOTP (SHA1, 30s, 6 digits) for MFA enrollment in API tests. */
function totpFromBase32(secret: string): string {
  const alphabet = "ABCDEFGHIJKLMNOPQRSTUVWXYZ234567";
  const cleaned = secret.replace(/=+$/g, "").toUpperCase().replace(/[^A-Z2-7]/g, "");
  let bits = "";
  for (const c of cleaned) {
    const val = alphabet.indexOf(c);
    if (val < 0) throw new Error("bad base32");
    bits += val.toString(2).padStart(5, "0");
  }
  const bytes: number[] = [];
  for (let i = 0; i + 8 <= bits.length; i += 8) {
    bytes.push(parseInt(bits.slice(i, i + 8), 2));
  }
  const key = Buffer.from(bytes);
  const counter = Math.floor(Date.now() / 1000 / 30);
  const buf = Buffer.alloc(8);
  buf.writeUInt32BE(Math.floor(counter / 0x100000000), 0);
  buf.writeUInt32BE(counter & 0xffffffff, 4);
  const hmac = createHmac("sha1", key).update(buf).digest();
  const offset = hmac[hmac.length - 1] & 0xf;
  const code =
    ((hmac[offset] & 0x7f) << 24) |
    ((hmac[offset + 1] & 0xff) << 16) |
    ((hmac[offset + 2] & 0xff) << 8) |
    (hmac[offset + 3] & 0xff);
  return String(code % 1_000_000).padStart(6, "0");
}

async function registerLoginMfa(request: APIRequestContext) {
  const stamp = Date.now();
  const email = `pw${stamp}@example.com`;
  const username = `pw${stamp}`;
  const password = "Password1";
  let r = await request.post(`${API}/api/auth/register`, {
    data: { email, username, password },
  });
  expect(r.ok()).toBeTruthy();
  r = await request.post(`${API}/api/auth/login`, {
    data: { login: email, password },
  });
  expect(r.ok()).toBeTruthy();
  r = await request.post(`${API}/api/auth/mfa/start`);
  expect(r.ok()).toBeTruthy();
  const { secret } = await r.json();
  r = await request.post(`${API}/api/auth/mfa/verify`, {
    data: { code: totpFromBase32(secret), secret },
  });
  expect(r.ok()).toBeTruthy();
  return { email, username, password };
}

test.describe("API-backed feature flows via request", () => {
  test("workspace quota and metrics", async ({ request }) => {
    await registerLoginMfa(request);
    const metrics = await (await request.get(`${API}/api/metrics`)).json();
    expect(metrics.max_workspaces_per_user).toBe(5);

    for (let i = 0; i < 5; i++) {
      const r = await request.post(`${API}/api/workspaces`, { data: { name: `ws${i}` } });
      expect(r.ok()).toBeTruthy();
    }
    const overflow = await request.post(`${API}/api/workspaces`, { data: { name: "x" } });
    expect(overflow.status()).toBe(400);
  });

  test("upload text source and list jobs", async ({ request }) => {
    await registerLoginMfa(request);
    const ws = await (await request.post(`${API}/api/workspaces`, { data: { name: "docs" } })).json();
    const r = await request.post(`${API}/api/workspaces/${ws.id}/sources`, {
      multipart: {
        file: {
          name: "hello.txt",
          mimeType: "text/plain",
          buffer: Buffer.from("Playwright feature coverage document about citations.\n".repeat(10)),
        },
      },
    });
    expect(r.ok()).toBeTruthy();
    const jobs = await (await request.get(`${API}/api/workspaces/${ws.id}/jobs`)).json();
    expect(jobs.length).toBeGreaterThan(0);
  });

  test("SSRF web source blocked", async ({ request }) => {
    await registerLoginMfa(request);
    const ws = await (await request.post(`${API}/api/workspaces`, { data: { name: "web" } })).json();
    const r = await request.post(`${API}/api/workspaces/${ws.id}/sources/web`, {
      data: { url: "http://127.0.0.1/admin" },
    });
    expect(r.status()).toBe(400);
  });
});
