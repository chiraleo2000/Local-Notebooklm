"use client";

import { FormEvent, useCallback, useEffect, useMemo, useRef, useState } from "react";
import { useRouter } from "next/navigation";
import { API_URL, api } from "@/lib/api";

type User = { id: string; email: string; username: string; mfa_enabled: boolean };
type Workspace = { id: string; name: string; description: string; file_count: number };
type Source = { id: string; filename: string; size_bytes: number; status: string; error?: string };
type Job = { id: string; job_type: string; status: string; stage: string; progress: number; error?: string };
type Chat = { id: string; title: string };
type Citation = { index: number; chunk_id: string; source_id: string };
type Msg = { id: string; role: "user" | "assistant"; content: string; citations?: Citation[] };

type StreamHandlers = {
  onCitations: (citations: Citation[]) => void;
  onToken: (token: string) => void;
  onError: (message: string) => void;
};

type SsePayload = {
  type?: string;
  citations?: Citation[];
  token?: string;
  error?: string;
};

function dispatchSsePayload(payload: SsePayload, handlers: StreamHandlers) {
  switch (payload.type) {
    case "citations":
      handlers.onCitations(payload.citations || []);
      return;
    case "token":
      if (payload.token) handlers.onToken(payload.token);
      return;
    case "error":
      if (payload.error) handlers.onError(payload.error);
      return;
    default:
      return;
  }
}

function handleSsePart(part: string, handlers: StreamHandlers) {
  const line = part.trim();
  if (!line.startsWith("data: ")) return;
  dispatchSsePayload(JSON.parse(line.slice(6)) as SsePayload, handlers);
}

async function consumeChatSse(body: ReadableStream<Uint8Array>, handlers: StreamHandlers) {
  const reader = body.getReader();
  const decoder = new TextDecoder();
  let buf = "";
  while (true) {
    const { done, value } = await reader.read();
    if (done) break;
    buf += decoder.decode(value, { stream: true });
    const parts = buf.split("\n\n");
    buf = parts.pop() || "";
    parts.forEach((part) => handleSsePart(part, handlers));
  }
}

export default function AppPage() {
  const router = useRouter();
  const [user, setUser] = useState<User | null>(null);
  const [workspaces, setWorkspaces] = useState<Workspace[]>([]);
  const [workspaceId, setWorkspaceId] = useState<string>("");
  const [sources, setSources] = useState<Source[]>([]);
  const [jobs, setJobs] = useState<Job[]>([]);
  const [chats, setChats] = useState<Chat[]>([]);
  const [chatId, setChatId] = useState<string>("");
  const [messages, setMessages] = useState<Msg[]>([]);
  const [input, setInput] = useState("");
  const [error, setError] = useState("");
  const [jobsOpen, setJobsOpen] = useState(false);
  const [theme, setTheme] = useState<"dark" | "light">("dark");
  const [streaming, setStreaming] = useState(false);
  const fileRef = useRef<HTMLInputElement>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  const activeWs = useMemo(() => workspaces.find((w) => w.id === workspaceId), [workspaces, workspaceId]);

  const refreshWorkspaces = useCallback(async () => {
    const list = await api<Workspace[]>("/api/workspaces");
    setWorkspaces(list);
    if (!workspaceId && list[0]) setWorkspaceId(list[0].id);
  }, [workspaceId]);

  const refreshWorkspaceData = useCallback(async (wid: string) => {
    if (!wid) return;
    const [srcs, jbs, chs] = await Promise.all([
      api<Source[]>(`/api/workspaces/${wid}/sources`),
      api<Job[]>(`/api/workspaces/${wid}/jobs`),
      api<Chat[]>(`/api/workspaces/${wid}/chats`),
    ]);
    setSources(srcs);
    setJobs(jbs);
    setChats(chs);
    if (!chatId && chs[0]) setChatId(chs[0].id);
  }, [chatId]);

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);

  useEffect(() => {
    api<User>("/api/auth/me")
      .then(async (u) => {
        if (!u.mfa_enabled) {
          router.replace("/mfa");
          return;
        }
        setUser(u);
        await refreshWorkspaces();
      })
      .catch(() => router.replace("/login"));
  }, [router, refreshWorkspaces]);

  useEffect(() => {
    if (workspaceId) refreshWorkspaceData(workspaceId).catch((e) => setError(String(e.message || e)));
  }, [workspaceId, refreshWorkspaceData]);

  useEffect(() => {
    if (!workspaceId) return;
    const t = setInterval(() => {
      refreshWorkspaceData(workspaceId).catch(() => {});
    }, 2000);
    return () => clearInterval(t);
  }, [workspaceId, refreshWorkspaceData]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streaming]);

  async function createWorkspace() {
    const name = prompt("Workspace name?");
    if (!name) return;
    try {
      const w = await api<Workspace>("/api/workspaces", {
        method: "POST",
        body: JSON.stringify({ name, description: "" }),
      });
      await refreshWorkspaces();
      setWorkspaceId(w.id);
    } catch (e) {
      setError(e instanceof Error ? e.message : "Failed");
    }
  }

  async function createChat() {
    if (!workspaceId) return;
    const c = await api<Chat>(`/api/workspaces/${workspaceId}/chats`, {
      method: "POST",
      body: JSON.stringify({ title: "New chat" }),
    });
    setChats((prev) => [c, ...prev]);
    setChatId(c.id);
    setMessages([]);
  }

  async function onUpload(file: File) {
    if (!workspaceId) return;
    if (file.size > 100 * 1024 * 1024) {
      setError("File exceeds 100 MB");
      return;
    }
    if (sources.length >= 10) {
      setError("File limit reached (10 per workspace)");
      return;
    }
    const fd = new FormData();
    fd.append("file", file);
    const res = await fetch(`${API_URL}/api/workspaces/${workspaceId}/sources`, {
      method: "POST",
      body: fd,
      credentials: "include",
    });
    if (!res.ok) {
      const j = await res.json().catch(() => ({}));
      setError(j.detail || "Upload failed");
      return;
    }
    setJobsOpen(true);
    await refreshWorkspaceData(workspaceId);
  }

  async function sendMessage(e: FormEvent) {
    e.preventDefault();
    if (!chatId || !input.trim() || streaming) return;
    const content = input.trim();
    setInput("");
    setMessages((m) => [...m, { id: crypto.randomUUID(), role: "user", content }]);
    setStreaming(true);
    setError("");
    try {
      const res = await fetch(`${API_URL}/api/chats/${chatId}/messages`, {
        method: "POST",
        credentials: "include",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ content }),
      });
      if (!res.ok || !res.body) throw new Error("Chat failed");
      let assistant = "";
      let citations: Citation[] = [];
      const assistantId = crypto.randomUUID();
      setMessages((m) => [...m, { id: assistantId, role: "assistant", content: "" }]);
      await consumeChatSse(res.body, {
        onCitations: (next) => {
          citations = next;
        },
        onToken: (token) => {
          assistant += token;
          setMessages((m) => {
            const copy = [...m];
            copy[copy.length - 1] = { id: assistantId, role: "assistant", content: assistant, citations };
            return copy;
          });
        },
        onError: (message) => setError(message),
      });
    } catch (err) {
      setError(err instanceof Error ? err.message : "Stream error");
    } finally {
      setStreaming(false);
    }
  }

  async function logout() {
    await api("/api/auth/logout", { method: "POST" });
    router.push("/login");
  }

  async function startPodcast() {
    if (!workspaceId) return;
    await api(`/api/workspaces/${workspaceId}/podcast`, { method: "POST" });
    setJobsOpen(true);
  }

  return (
    <div style={{ display: "grid", gridTemplateColumns: "var(--sidebar) 1fr", minHeight: "100vh" }}>
      <aside
        style={{
          borderRight: "1px solid var(--border)",
          background: "color-mix(in srgb, var(--bg-elev) 88%, transparent)",
          padding: "1rem",
          display: "flex",
          flexDirection: "column",
          gap: "1rem",
        }}
      >
        <div className="row" style={{ justifyContent: "space-between" }}>
          <strong>Local NotebookLM</strong>
          <button type="button" className="ghost" onClick={() => setTheme(theme === "dark" ? "light" : "dark")}>
            {theme === "dark" ? "Light" : "Dark"}
          </button>
        </div>
        <div className="muted" style={{ fontSize: 13 }}>
          {user?.username} · workspaces {workspaces.length}/5
        </div>
        <div className="stack">
          <div className="row" style={{ justifyContent: "space-between" }}>
            <span>Workspaces</span>
            <button type="button" onClick={createWorkspace}>
              +
            </button>
          </div>
          {workspaces.map((w) => (
            <button
              type="button"
              key={w.id}
              className={w.id === workspaceId ? "primary" : "ghost"}
              style={{ textAlign: "left" }}
              onClick={() => {
                setWorkspaceId(w.id);
                setChatId("");
                setMessages([]);
              }}
            >
              {w.name}
              <div className="muted" style={{ fontSize: 12 }}>
                files {w.file_count}/10
              </div>
            </button>
          ))}
        </div>
        <div className="stack">
          <div className="row" style={{ justifyContent: "space-between" }}>
            <span>Chats</span>
            <button type="button" onClick={createChat} disabled={!workspaceId}>
              +
            </button>
          </div>
          {chats.map((c) => (
            <button
              type="button"
              key={c.id}
              className={c.id === chatId ? "primary" : "ghost"}
              style={{ textAlign: "left" }}
              onClick={() => {
                setChatId(c.id);
                setMessages([]);
              }}
            >
              {c.title}
            </button>
          ))}
        </div>
        <div style={{ marginTop: "auto" }} className="stack">
          <button type="button" onClick={() => setJobsOpen((v) => !v)}>
            Jobs
          </button>
          <button type="button" onClick={logout}>
            Logout
          </button>
        </div>
      </aside>

      <section style={{ display: "grid", gridTemplateRows: "auto 1fr auto", minHeight: "100vh" }}>
        <header
          style={{
            padding: "1rem 1.25rem",
            borderBottom: "1px solid var(--border)",
            display: "flex",
            gap: "0.75rem",
            alignItems: "center",
            flexWrap: "wrap",
          }}
        >
          <div>
            <strong>{activeWs?.name || "Select a workspace"}</strong>
            <div className="muted" style={{ fontSize: 13 }}>
              Quota: {sources.length}/10 files · max 100 MB each
            </div>
          </div>
          <div style={{ marginLeft: "auto" }} className="row">
            <input
              ref={fileRef}
              type="file"
              hidden
              onChange={(e) => {
                const f = e.target.files?.[0];
                if (f) onUpload(f);
                e.target.value = "";
              }}
            />
            <button type="button" onClick={() => fileRef.current?.click()} disabled={!workspaceId}>
              Upload
            </button>
            <button
              type="button"
              onClick={async () => {
                if (!workspaceId) return;
                const url = prompt("Web URL to ingest?");
                if (!url) return;
                try {
                  await api(`/api/workspaces/${workspaceId}/sources/web`, {
                    method: "POST",
                    body: JSON.stringify({ url }),
                  });
                  setJobsOpen(true);
                  await refreshWorkspaceData(workspaceId);
                } catch (e) {
                  setError(e instanceof Error ? e.message : "Web ingest failed");
                }
              }}
              disabled={!workspaceId}
            >
              Add URL
            </button>
            <button type="button" onClick={startPodcast} disabled={!workspaceId}>
              Podcast
            </button>
          </div>
        </header>

        <div style={{ display: "grid", gridTemplateColumns: jobsOpen ? "1fr 320px" : "1fr" }}>
          <main style={{ padding: "1.25rem", overflow: "auto" }} className="stack">
            {error && <div className="error">{error}</div>}
            {!chatId && <p className="muted">Create or select a chat to begin.</p>}
            {messages.map((m) => (
              <div key={m.id} className="card stack">
                <strong style={{ textTransform: "uppercase", fontSize: 12, color: "var(--muted)" }}>{m.role}</strong>
                <div style={{ whiteSpace: "pre-wrap", lineHeight: 1.55 }}>{m.content}</div>
                {m.citations && m.citations.length > 0 && (
                  <div className="row" style={{ flexWrap: "wrap" }}>
                    {m.citations.map((c) => (
                      <span
                        key={c.chunk_id}
                        style={{
                          border: "1px solid var(--border)",
                          borderRadius: 999,
                          padding: "0.15rem 0.55rem",
                          fontSize: 12,
                          background: "var(--bg-soft)",
                        }}
                        title={c.chunk_id}
                      >
                        [{c.index}] source {c.source_id.slice(0, 8)}
                      </span>
                    ))}
                  </div>
                )}
              </div>
            ))}
            <div ref={bottomRef} />
          </main>
          {jobsOpen && (
            <aside style={{ borderLeft: "1px solid var(--border)", padding: "1rem" }} className="stack">
              <strong>Jobs</strong>
              {jobs.length === 0 && <p className="muted">No jobs yet</p>}
              {jobs.map((j) => (
                <div key={j.id} className="card" style={{ padding: "0.75rem" }}>
                  <div>
                    {j.job_type} · {j.status}
                  </div>
                  <div className="muted" style={{ fontSize: 12 }}>
                    {j.stage} · {j.progress}%
                  </div>
                  {j.error && <div className="error">{j.error}</div>}
                </div>
              ))}
              <strong>Sources</strong>
              {sources.map((s) => (
                <div key={s.id} className="card" style={{ padding: "0.75rem" }}>
                  <div>{s.filename}</div>
                  <div className="muted" style={{ fontSize: 12 }}>
                    {s.status} · {(s.size_bytes / (1024 * 1024)).toFixed(2)} MB
                  </div>
                </div>
              ))}
            </aside>
          )}
        </div>

        <form
          onSubmit={sendMessage}
          style={{
            padding: "1rem 1.25rem",
            borderTop: "1px solid var(--border)",
            display: "flex",
            gap: "0.75rem",
          }}
        >
          <input
            placeholder="Ask about your sources…"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            disabled={!chatId || streaming}
          />
          <button type="submit" className="primary" disabled={!chatId || streaming || !input.trim()}>
            {streaming ? "…" : "Send"}
          </button>
        </form>
      </section>
    </div>
  );
}
