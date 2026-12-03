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

export async function apiGet<T>(path: string): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    headers: { Accept: "application/json" },
  });
  if (!response.ok) {
    throw new Error(`Request failed with status ${response.status}`);
  }
  return (await response.json()) as T;
}
