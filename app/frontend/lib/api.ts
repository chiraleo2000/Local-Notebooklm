export const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:3101";

function formatDetail(detail: unknown): string {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((item) => {
        if (item && typeof item === "object" && "msg" in item) {
          return String((item as { msg: string }).msg);
        }
        return JSON.stringify(item);
      })
      .join("; ");
  }
  if (detail && typeof detail === "object") return JSON.stringify(detail);
  if (typeof detail === "number" || typeof detail === "boolean" || typeof detail === "bigint") {
    return String(detail);
  }
  return "Request failed";
}

export async function api<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = {};
  if (!(init.body instanceof FormData)) {
    headers["Content-Type"] = "application/json";
  }
  if (init.headers) {
    const incoming = new Headers(init.headers);
    incoming.forEach((value, key) => {
      headers[key] = value;
    });
  }
  const res = await fetch(`${API_URL}${path}`, {
    ...init,
    credentials: "include",
    headers,
  });
  if (!res.ok) {
    let detail: unknown = res.statusText;
    try {
      const j = await res.json();
      detail = j.detail ?? j;
    } catch {
      /* keep statusText */
    }
    throw new Error(formatDetail(detail));
  }
  if (res.status === 204) return undefined as T;
  return res.json();
}
