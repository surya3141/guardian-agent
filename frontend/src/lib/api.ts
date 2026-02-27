/**
 * API client for Guardian Agent backend.
 */

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

type FetchOptions = RequestInit & { token?: string };

async function apiFetch<T>(path: string, opts: FetchOptions = {}): Promise<T> {
  const { token, headers: extraHeaders, ...rest } = opts;
  const headers: Record<string, string> = {
    "Content-Type": "application/json",
    ...(extraHeaders as Record<string, string>),
  };
  if (token) {
    headers["Authorization"] = `Bearer ${token}`;
  }
  const res = await fetch(`${API_BASE}${path}`, { headers, ...rest });
  if (!res.ok) {
    const body = await res.text();
    throw new Error(`API ${res.status}: ${body}`);
  }
  return res.json();
}

// ── Auth ──────────────────────────────────────────────────

export async function login(username: string, password: string) {
  return apiFetch<{ access_token: string }>("/api/v1/auth/login", {
    method: "POST",
    body: JSON.stringify({ username, password }),
  });
}

export async function register(username: string, email: string, password: string, role = "viewer") {
  return apiFetch("/api/v1/auth/register", {
    method: "POST",
    body: JSON.stringify({ username, email, password, role }),
  });
}

// ── Actions ──────────────────────────────────────────────

export async function listActions(token: string, params?: Record<string, string>) {
  const qs = params ? "?" + new URLSearchParams(params).toString() : "";
  return apiFetch<{ items: any[]; total: number }>(`/api/v1/actions${qs}`, { token });
}

export async function getAction(token: string, id: string) {
  return apiFetch<any>(`/api/v1/actions/${id}`, { token });
}

export async function createAction(token: string, data: any) {
  return apiFetch<any>("/api/v1/actions", {
    method: "POST",
    body: JSON.stringify(data),
    token,
  });
}

export async function scoreAction(token: string, id: string) {
  return apiFetch<any>(`/api/v1/actions/${id}/score`, { method: "POST", token });
}

// ── Policies ─────────────────────────────────────────────

export async function listPolicies(token: string) {
  return apiFetch<{ items: any[]; total: number }>("/api/v1/policies", { token });
}

export async function createPolicy(token: string, data: any) {
  return apiFetch<any>("/api/v1/policies", {
    method: "POST",
    body: JSON.stringify(data),
    token,
  });
}

export async function updatePolicy(token: string, id: string, data: any) {
  return apiFetch<any>(`/api/v1/policies/${id}`, {
    method: "PUT",
    body: JSON.stringify(data),
    token,
  });
}

// ── Approvals ────────────────────────────────────────────

export async function listPendingApprovals(token: string) {
  return apiFetch<{ items: any[]; total: number }>("/api/v1/approvals/pending", { token });
}

export async function decideApproval(token: string, id: string, decision: string, reason?: string) {
  return apiFetch<any>(`/api/v1/approvals/${id}/decide`, {
    method: "POST",
    body: JSON.stringify({ decision, reason }),
    token,
  });
}

// ── Analytics ────────────────────────────────────────────

export async function getAnalyticsSummary(token: string) {
  return apiFetch<any>("/api/v1/analytics/summary", { token });
}

// ── Risk Logs ────────────────────────────────────────────

export async function listRiskLogs(token: string) {
  return apiFetch<{ items: any[]; total: number }>("/api/v1/risk-logs", { token });
}

// ── SSE Monitoring ───────────────────────────────────────

export function subscribeToStream(token: string, onMessage: (data: any) => void): EventSource {
  const es = new EventSource(`${API_BASE}/api/v1/monitoring/stream`);
  es.onmessage = (event) => {
    try {
      onMessage(JSON.parse(event.data));
    } catch {
      // ignore parse errors
    }
  };
  return es;
}
