import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";

import {
  exportUrl,
  getDraft,
  levelDraft,
  listVersions,
  postDraft,
  startDraft,
} from "../api/client";
import type { DraftVersion, JobDraft, Posting } from "../types";

export function WorkspacePage() {
  const { draftId = "" } = useParams();
  const [draft, setDraft] = useState<JobDraft | null>(null);
  const [versions, setVersions] = useState<DraftVersion[]>([]);
  const [posting, setPosting] = useState<Posting | null>(null);
  const [busy, setBusy] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  const refresh = useCallback(async () => {
    const [nextDraft, nextVersions] = await Promise.all([
      getDraft(draftId),
      listVersions(draftId),
    ]);
    setDraft(nextDraft);
    setVersions(nextVersions);
  }, [draftId]);

  useEffect(() => {
    refresh().catch((err: unknown) => setError(String(err)));
  }, [refresh]);

  async function run(label: string, action: () => Promise<unknown>) {
    setBusy(label);
    setError(null);
    try {
      await action();
      await refresh();
    } catch (err) {
      setError(err instanceof Error ? err.message : String(err));
    } finally {
      setBusy(null);
    }
  }

  if (!draft) {
    return <p className="muted">{error ?? "Loading…"}</p>;
  }

  const latest = versions[0];
  const content = latest?.content;
  const level = content?.level ?? null;
  const locked = busy !== null;

  return (
    <section>
      <Link to="/">← New draft</Link>
      <h2>{draft.title}</h2>
      <p className="muted">
        {draft.location} · {draft.role_family} · status: {draft.status}
      </p>

      <div className="actions">
        <button
          disabled={locked || draft.status === "posted"}
          onClick={() => run("draft", () => startDraft(draft.id))}
        >
          {busy === "draft" ? "Generating…" : "Generate draft"}
        </button>
        <button
          disabled={locked || versions.length === 0 || draft.status === "posted"}
          onClick={() => run("level", () => levelDraft(draft.id))}
        >
          {busy === "level" ? "Leveling…" : "Level for role family"}
        </button>
        <button
          disabled={locked || versions.length === 0}
          onClick={() =>
            run("post", async () => {
              const result = await postDraft(draft.id);
              setPosting(result);
            })
          }
        >
          {busy === "post" ? "Posting…" : "Post to ATS"}
        </button>
        {latest && <a href={exportUrl(draft.id, "markdown")}>Download markdown</a>}
        {latest && <a href={exportUrl(draft.id, "json")}>Download JSON</a>}
      </div>

      {error && <p className="error">{error}</p>}
      {posting?.external_id && <p className="success">Posted as {posting.external_id}</p>}

      {content && (
        <article className="jd">
          {level && (
            <p className="level">
              <strong>Level {level}</strong> — {content.level_rationale}
            </p>
          )}

          <h3>Summary</h3>
          <p>{content.summary}</p>

          <h3>Responsibilities</h3>
          <ul>
            {content.responsibilities.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>

          <h3>Requirements</h3>
          <ul>
            {content.requirements.map((item) => (
              <li key={item}>{item}</li>
            ))}
          </ul>

          {content.nice_to_haves.length > 0 && (
            <>
              <h3>Nice to have</h3>
              <ul>
                {content.nice_to_haves.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </>
          )}

          {content.gaps && content.gaps.length > 0 && (
            <>
              <h3>Level gaps</h3>
              <ul>
                {content.gaps.map((item) => (
                  <li key={item}>{item}</li>
                ))}
              </ul>
            </>
          )}
        </article>
      )}
    </section>
  );
}