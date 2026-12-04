# JD Assistant

Turn a hiring manager's bullet points into a leveled, postable job description.

## What it does

1. **Intake** — title, role family, location, must-haves, raw responsibilities.
2. **Draft** — the LLM writes a structured JD (summary, responsibilities, requirements).
3. **Level** — the same JD is rewritten against a role-family rubric (L2–L5) with rationale, gaps
   and a change list.
4. **Publish** — export as Markdown/JSON, or post through an ATS adapter (`mock` today,
   `workday` once credentials exist).

## Local run

```bash
cd backend
cp .env.example .env      # LLM_PROVIDER=fake works with no key
uv sync
uv run uvicorn app.main:app --reload --port 8000

cd ../frontend
npm install
npm run dev               # http://localhost:5173
```

Use a real model by setting `LLM_PROVIDER=openai` and `OPENAI_API_KEY` in `backend/.env`.

## Tests

```bash
cd backend && uv run pytest && uv run ruff check .
cd frontend && npm test && npx tsc --noEmit
cd frontend && npx playwright install --with-deps chromium && npx playwright test
```

## Design

- `LLMClient` protocol (`backend/app/services/llm.py`): `OpenAIClient` in production,
  `FakeLLMClient` for tests, CI and demos.
- `AtsAdapter` protocol (`backend/app/services/ats/base.py`): `MockAtsAdapter`,
  `WorkdayAdapter` (see `docs/workday-integration.md`).
- SQLite via SQLModel; `job_drafts` → `draft_versions` → `postings`.
- API reference: `docs/api.md`. Process: `docs/sdlc.md`.

## Not in v1

- Authentication and multi-user tenancy.
- Editing generated text in the UI (regenerate instead).
- Recruiter-side approval workflow, compensation bands, PDF export.