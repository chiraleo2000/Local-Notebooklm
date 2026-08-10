"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { QRCodeSVG } from "qrcode.react";
import { api } from "@/lib/api";

export default function MfaPage() {
  const router = useRouter();
  const [uri, setUri] = useState("");
  const [secret, setSecret] = useState("");
  const [code, setCode] = useState("");
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    api<{ mfa_enabled: boolean }>("/api/auth/me")
      .then((u) => {
        if (u.mfa_enabled) router.replace("/app");
        else
          return api<{ secret: string; otpauth_uri: string }>("/api/auth/mfa/start", { method: "POST" }).then((r) => {
            setSecret(r.secret);
            setUri(r.otpauth_uri);
          });
      })
      .catch(() => router.replace("/login"));
  }, [router]);

  async function verify() {
    setBusy(true);
    setError("");
    try {
      await api("/api/auth/mfa/verify", {
        method: "POST",
        body: JSON.stringify({ code, secret }),
      });
      router.push("/app");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Invalid code");
    } finally {
      setBusy(false);
    }
  }

  return (
    <main className="stack" style={{ maxWidth: 480, margin: "8vh auto", padding: "1rem" }}>
      <div className="card stack">
        <h1 style={{ margin: 0 }}>Enable MFA</h1>
        <p className="muted">Scan with an authenticator app, then enter a 6-digit code. Required before workspaces.</p>
        {uri ? (
          <div className="row" style={{ justifyContent: "center", padding: "1rem", background: "#fff", borderRadius: 12 }}>
            <QRCodeSVG value={uri} size={180} />
          </div>
        ) : (
          <p className="muted">Preparing enrollment…</p>
        )}
        {secret && (
          <code className="muted" style={{ fontFamily: "var(--mono)", fontSize: 12, wordBreak: "break-all" }}>
            {secret}
          </code>
        )}
        <input placeholder="123456" value={code} onChange={(e) => setCode(e.target.value)} maxLength={8} />
        {error && <div className="error">{error}</div>}
        <button
          type="button"
          className="primary"
          disabled={busy || !code}
          onClick={verify}
        >
          {busy ? "Verifying…" : "Verify & continue"}
        </button>
      </div>
    </main>
  );
}
