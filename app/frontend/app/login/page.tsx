"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { api } from "@/lib/api";

export default function LoginPage() {
  const router = useRouter();
  const [login, setLogin] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      const user = await api<{ mfa_enabled: boolean }>("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({ login, password }),
      });
      router.push(user.mfa_enabled ? "/app" : "/mfa");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Login failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="stack" style={{ maxWidth: 420, margin: "10vh auto", padding: "1rem" }}>
      <div className="card stack">
        <div>
          <h1 style={{ margin: 0 }}>Local NotebookLM</h1>
          <p className="muted">Sign in — zero vendor API keys</p>
        </div>
        <form className="stack" onSubmit={onSubmit}>
          <input placeholder="Email or username" value={login} onChange={(e) => setLogin(e.target.value)} required />
          <input
            type="password"
            placeholder="Password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
          {error && <div className="error">{error}</div>}
          <button className="primary" disabled={busy} type="submit">
            {busy ? "Signing in…" : "Sign in"}
          </button>
        </form>
        <p className="muted">
          No account? <Link href="/register">Register</Link>
        </p>
      </div>
    </main>
  );
}
