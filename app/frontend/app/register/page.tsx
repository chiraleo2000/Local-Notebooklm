"use client";

import Link from "next/link";
import { useRouter } from "next/navigation";
import { FormEvent, useState } from "react";
import { api } from "@/lib/api";

export default function RegisterPage() {
  const router = useRouter();
  const [email, setEmail] = useState("");
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError("");
    try {
      await api("/api/auth/register", {
        method: "POST",
        body: JSON.stringify({ email, username, password }),
      });
      await api("/api/auth/login", {
        method: "POST",
        body: JSON.stringify({ login: email, password }),
      });
      router.push("/mfa");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Register failed");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="stack" style={{ maxWidth: 420, margin: "10vh auto", padding: "1rem" }}>
      <div className="card stack">
        <div>
          <h1 style={{ margin: 0 }}>Create account</h1>
          <p className="muted">Password: 8+ chars, 1 uppercase, 1 digit</p>
        </div>
        <form className="stack" onSubmit={onSubmit}>
          <input type="email" placeholder="Email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          <input placeholder="Username" value={username} onChange={(e) => setUsername(e.target.value)} required />
          <input
            type="password"
            placeholder="Password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            required
          />
          {error && <div className="error">{error}</div>}
          <button className="primary" disabled={busy} type="submit">
            {busy ? "Creating…" : "Register"}
          </button>
        </form>
        <p className="muted">
          Have an account? <Link href="/login">Sign in</Link>
        </p>
      </div>
    </main>
  );
}
