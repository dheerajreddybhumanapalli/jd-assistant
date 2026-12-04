import { useEffect, useState } from "react";
import type { ChangeEvent, FormEvent } from "react";
import { useNavigate } from "react-router-dom";

import { createDraft, listFamilies } from "../api/client";
import { parseLines } from "../lib/parseLines";
import type { RoleFamilySummary } from "../types";

const EMPTY_FORM = {
  title: "",
  role_family: "engineering",
  location: "",
  employment_type: "full_time",
  seniority_hint: "",
  team_context: "",
  must_haves: "",
  nice_to_haves: "",
  responsibilities_raw: "",
};

export function IntakePage() {
  const [form, setForm] = useState(EMPTY_FORM);
  const [families, setFamilies] = useState<RoleFamilySummary[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);
  const navigate = useNavigate();

  useEffect(() => {
    listFamilies()
      .then((body) => setFamilies(body.families))
      .catch((err: unknown) => setError(String(err)));
  }, []);

  function update(field: keyof typeof EMPTY_FORM) {
    return (event: ChangeEvent<HTMLInputElement | HTMLTextAreaElement | HTMLSelectElement>) => {
      const value = event.target.value;
      setForm((current) => ({ ...current, [field]: value }));
    };
  }

  async function onSubmit(event: FormEvent) {
    event.preventDefault();
    setBusy(true);
    setError(null);
    try {
      const draft = await createDraft({
        ...form,
        seniority_hint: form.seniority_hint || null,
        must_haves: parseLines(form.must_haves),
        nice_to_haves: parseLines(form.nice_to_haves),
      });
      navigate(`/drafts/${draft.id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="card">
      <h1>New job description</h1>
      <p className="muted">
        Start with what you know. The assistant drafts the description, then levels it against the
        role family rubric.
      </p>

      <form onSubmit={onSubmit} className="form">
        <label htmlFor="title">Job title</label>
        <input id="title" required minLength={3} value={form.title} onChange={update("title")} />

        <label htmlFor="role_family">Role family</label>
        <select id="role_family" value={form.role_family} onChange={update("role_family")}>
          {families.map((family) => (
            <option key={family.key} value={family.key}>
              {family.label}
            </option>
          ))}
        </select>

        <label htmlFor="location">Location</label>
        <input id="location" required value={form.location} onChange={update("location")} />

        <label htmlFor="employment_type">Employment type</label>
        <select
          id="employment_type"
          value={form.employment_type}
          onChange={update("employment_type")}
        >
          <option value="full_time">Full time</option>
          <option value="part_time">Part time</option>
          <option value="contract">Contract</option>
          <option value="internship">Internship</option>
        </select>

        <label htmlFor="seniority_hint">Seniority hint</label>
        <input
          id="seniority_hint"
          placeholder="e.g. senior, staff"
          value={form.seniority_hint}
          onChange={update("seniority_hint")}
        />

        <label htmlFor="team_context">Team context</label>
        <textarea id="team_context" rows={3} value={form.team_context} onChange={update("team_context")} />

        <label htmlFor="must_haves">Must-haves (one per line)</label>
        <textarea id="must_haves" rows={4} value={form.must_haves} onChange={update("must_haves")} />

        <label htmlFor="nice_to_haves">Nice-to-haves (one per line)</label>
        <textarea
          id="nice_to_haves"
          rows={3}
          value={form.nice_to_haves}
          onChange={update("nice_to_haves")}
        />

        <label htmlFor="responsibilities_raw">Raw responsibilities</label>
        <textarea
          id="responsibilities_raw"
          rows={4}
          value={form.responsibilities_raw}
          onChange={update("responsibilities_raw")}
        />

        {error && <p className="error">{error}</p>}

        <button type="submit" disabled={busy}>
          {busy ? "Creating…" : "Create draft"}
        </button>
      </form>
    </section>
  );
}