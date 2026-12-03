const API_BASE_URL = import.meta.env.VITE_API_BASE_URL ?? "";

export interface HealthResponse {
  status: "ok";
  mode: "mock" | "real";
  last_source: "mock" | "real" | "fallback";
}

export interface SeniorResponse {
  id: string;
  name: string;
  created_at: string;
  demo: boolean;
}

export interface AlertResponse {
  id: number;
  type: string;
}

export interface ResultSource {
  kind: "mock" | "real" | "fallback";
  label: "Demo result" | "Live AI";
  message: string | null;
  model_id: string | null;
}

export interface ScamCheckResponse {
  id: string;
  risk: "low" | "medium" | "high";
  rule_hits: string[];
  summary: string;
  warning_signs: string[];
  recommended_action: string;
  source: ResultSource;
}

export interface ActionResponse {
  id: string;
  status: string;
  kind: string;
}

export async function apiGet<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    throw new Error(`Request failed with status ${response.status}`);
  }
  return (await response.json()) as T;
}

export async function apiPost<T>(
  path: string,
  body?: unknown,
  headers: Record<string, string> = {},
  signal?: AbortSignal,
): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "POST",
    headers: {
      Accept: "application/json",
      ...(body === undefined ? {} : { "Content-Type": "application/json" }),
      ...headers,
    },
    body: body === undefined ? undefined : JSON.stringify(body),
    signal,
  });
  if (!response.ok) {
    throw new Error(`Request failed with status ${response.status}`);
  }
  return (await response.json()) as T;
}
