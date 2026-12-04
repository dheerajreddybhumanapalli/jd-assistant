import type {
  DraftCreatePayload,
  DraftVersion,
  JobDraft,
  Posting,
  RoleFamilySummary,
} from "../types";

const BASE = import.meta.env.VITE_API_BASE ?? "";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${BASE}${path}`, {
    ...init,
    headers: { "Content-Type": "application/json", ...(init?.headers ?? {}) },
  });
  if (!response.ok) {
    throw new Error(`${response.status} ${await response.text()}`);
  }
  return (await response.json()) as T;
}

export const createDraft = (payload: DraftCreatePayload) =>
  request<JobDraft>("/api/drafts", { method: "POST", body: JSON.stringify(payload) });

export const getDraft = (id: string) => request<JobDraft>(`/api/drafts/${id}`);

export const listVersions = (id: string) =>
  request<DraftVersion[]>(`/api/drafts/${id}/versions`);

export const startDraft = (id: string) =>
  request<DraftVersion>(`/api/drafts/${id}/draft`, { method: "POST" });

export const levelDraft = (id: string, targetLevel?: string) =>
  request<DraftVersion>(`/api/drafts/${id}/level`, {
    method: "POST",
    body: JSON.stringify(targetLevel ? { target_level: targetLevel } : {}),
  });

export const postDraft = (id: string) =>
  request<Posting>(`/api/drafts/${id}/post`, { method: "POST" });

export const listFamilies = () =>
  request<{ families: RoleFamilySummary[] }>("/api/levels");

export const exportUrl = (id: string, format: "json" | "markdown") =>
  `${BASE}/api/drafts/${id}/export?format=${format}`;