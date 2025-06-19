export const API_URL = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

export const STAGES = ["wishlist", "applied", "screening", "interview", "offer", "rejected", "withdrawn"] as const;
export type Stage = (typeof STAGES)[number];

export type Application = {
  id: number; company: string; position: string; url: string; location: string; remote: boolean;
  salary_min: number | null; salary_max: number | null; currency: string; source: string;
  stage: Stage; position_in_stage: number; applied_on: string | null;
  next_action: string; next_action_on: string | null; notes: string;
  created_at: string; stage_changed_at: string; stale: boolean;
};
export type NewApplication = Pick<Application, "company" | "position" | "url" | "source"> & { stage: Stage };
export type Funnel = {
  steps: { stage: Stage; count: number; conversion: number | null }[];
  rejected: number; active: number; avg_days_to_first_reply: number | null;
};

const request = async <T>(path: string, init?: RequestInit): Promise<T> => {
  const response = await fetch(`${API_URL}/api${path}`, { headers: { "Content-Type": "application/json" }, ...init });
  const body = response.status === 204 ? {} : await response.json().catch(() => ({}));
  if (!response.ok) {
    const first = body.detail ?? Object.values(body)[0];
    throw new Error(Array.isArray(first) ? String(first[0]) : String(first ?? "Request failed."));
  }
  return body as T;
};

export const api = {
  list: () => request<Application[]>("/applications/"),
  create: (data: NewApplication) => request<Application>("/applications/", { method: "POST", body: JSON.stringify(data) }),
  update: (id: number, data: Partial<Application>) =>
    request<Application>(`/applications/${id}/`, { method: "PATCH", body: JSON.stringify(data) }),
  remove: (id: number) => request<void>(`/applications/${id}/`, { method: "DELETE" }),
  move: (id: number, stage: Stage, index: number) =>
    request<Application>(`/applications/${id}/move/`, { method: "POST", body: JSON.stringify({ stage, index }) }),
  stats: () => request<Funnel>("/stats/"),
  upcoming: () => request<Application[]>("/upcoming/"),
  exportUrl: `${API_URL}/api/applications/export/`,
};
