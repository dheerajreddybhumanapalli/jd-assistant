export type DraftStatus = "intake" | "drafted" | "leveled" | "posted";

export interface JobDraft {
  id: string;
  title: string;
  role_family: string;
  location: string;
  employment_type: string;
  seniority_hint: string | null;
  team_context: string;
  must_haves: string[];
  nice_to_haves: string[];
  responsibilities_raw: string;
  status: DraftStatus;
  created_at: string;
  updated_at: string;
}

export interface DraftContent {
  summary: string;
  responsibilities: string[];
  requirements: string[];
  nice_to_haves: string[];
}

export interface LeveledContent extends DraftContent {
  level: string;
  level_rationale: string;
  gaps: string[];
  changes: string[];
}

export type VersionContent = DraftContent & Partial<LeveledContent>;

export interface DraftVersion {
  id: string;
  draft_id: string;
  kind: "draft" | "leveled";
  content: VersionContent;
  model: string | null;
  prompt_version: string;
  created_at: string;
}

export interface Posting {
  id: string;
  draft_id: string;
  version_id: string;
  provider: string;
  external_id: string | null;
  status: "pending" | "posted" | "failed";
  error: string | null;
  created_at: string;
}

export interface DraftCreatePayload {
  title: string;
  role_family: string;
  location: string;
  employment_type: string;
  seniority_hint: string | null;
  team_context: string;
  must_haves: string[];
  nice_to_haves: string[];
  responsibilities_raw: string;
}

export interface RoleFamilySummary {
  key: string;
  label: string;
  levels: { key: string; label: string }[];
}