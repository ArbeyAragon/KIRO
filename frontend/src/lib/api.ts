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
  senior_id: string;
  status: ActionStatus;
  kind: "hazard" | "scam";
  source_type: "observation" | "scam_check" | "demo";
  source_id: string;
  title: string;
  assignee: string | null;
  created_at: string;
  updated_at: string;
}

export type ActionStatus =
  | "detected"
  | "confirmed"
  | "assigned"
  | "resolved"
  | "verified"
  | "dismissed";

export interface ActionHistoryResponse {
  id: number;
  action_id: string;
  event: string;
  from_status: ActionStatus | null;
  to_status: ActionStatus;
  actor_type: string;
  note: string | null;
  evidence_scan_id: string | null;
  created_at: string;
}

export interface ActionDetailResponse extends ActionResponse {
  history: ActionHistoryResponse[];
}

export interface CareAlertResponse {
  id: number;
  type: string;
  message: string;
  status: string;
  created_at: string;
}

export interface RoomResponse {
  id: string;
  name: string;
  senior_id: string;
  created_at: string;
  is_seed: boolean;
}

export interface SampleImageResponse {
  id: string;
  name: string;
  image_url: string;
}

export interface BoundingBoxResponse {
  x1: number;
  y1: number;
  x2: number;
  y2: number;
}

export interface ObservationResponse {
  id: string;
  scan_id: string;
  type: string;
  severity: number;
  position: string;
  bbox: BoundingBoxResponse;
  fix: string;
  fingerprint: string;
}

export interface ScanSummaryResponse {
  id: string;
  room_id: string;
  previous_scan_id: string | null;
  image_path: string;
  open_observations_index: number;
  source: ResultSource;
  created_at: string;
}

export interface ScanDetailResponse extends ScanSummaryResponse {
  observations: ObservationResponse[];
  verification_outcomes?: Array<{
    action_id: string;
    outcome: "verified" | "still_present" | "skipped_fallback";
  }>;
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

export async function apiPostForm<T>(path: string, body: FormData): Promise<T> {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "POST",
    headers: { Accept: "application/json" },
    body,
  });
  if (!response.ok) {
    throw new Error(`Request failed with status ${response.status}`);
  }
  return (await response.json()) as T;
}
