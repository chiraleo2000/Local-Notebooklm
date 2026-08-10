"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api";

type User = { id: string; email: string; username: string; mfa_enabled: boolean };

export default function HomePage() {
  const router = useRouter();
  const [checking, setChecking] = useState(true);

  useEffect(() => {
    api<User>("/api/auth/me")
      .then((u) => {
        if (!u.mfa_enabled) router.replace("/mfa");
        else router.replace("/app");
      })
      .catch(() => router.replace("/login"))
      .finally(() => setChecking(false));
  }, [router]);

  return (
    <main style={{ padding: "3rem", textAlign: "center" }}>
      <h1>Local NotebookLM</h1>
      <p className="muted">{checking ? "Loading…" : "Redirecting…"}</p>
    </main>
  );
}
