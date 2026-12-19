# JD Assistant

**From bullet points to a postable job description.** A hiring manager types what
they know — title, must-haves, raw responsibilities — and the app drafts a
structured JD, re-levels it against a role-family rubric (L2–L5) with rationale
and gaps, then exports it or posts it through a pluggable ATS adapter.

[![CI](https://github.com/dheerajreddybhumanapalli/jd-assistant/actions/workflows/ci.yml/badge.svg)](https://github.com/dheerajreddybhumanapalli/jd-assistant/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/python-3.12-blue)
![FastAPI](https://img.shields.io/badge/fastapi-009688)
![React](https://img.shields.io/badge/react-19-61dafb)
![License](https://img.shields.io/badge/license-MIT-green)

![Intake form](docs/screenshots/intake.png)

## The problem it solves

Writing a job description is slow and inconsistent. The same role gets described
differently by different managers, leveling is guesswork, and publishing means
copy-pasting into an ATS. This tool makes the whole path one flow:

- **Draft** — an LLM turns intake into a schema-validated JD (summary,
  responsibilities, requirements, nice-to-haves). Every response is
  Pydantic-validated; bad model output becomes an explicit `502`, never a
  half-broken page.
- **Level** — the same JD is rewritten against a role-family rubric with a
  `level_rationale`, `gaps` and a `changes` list, so a human can see *why* it
  landed at L3 and disagree.
- **Publish** — export as Markdown/JSON, or post through an `AtsAdapter`
  (`mock` today, `workday` once credentials exist). The adapter is the only
  thing that changes when the ATS does.

## Screenshots

| Intake | Leveled workspace |
|---|---|
| ![Intake](docs/screenshots/intake.png) | ![Workspace](docs/screenshots/workspace.png) |

## Try it in two minutes — no API key

```bash
git clone https://github.com/dheerajreddybhumanapalli/jd-assistant
cd jd-assistant

# backend (LLM_PROVIDER=fake works with no key)
cd backend
cp .env.example .env
uv sync
uv run uvicorn app.main:app --reload --port 8000

# frontend (second terminal)
cd ../frontend
npm install
npm run dev               # http://localhost:5173
```

Open http://localhost:5173, fill the form, then **Generate draft → Level for
role family → Post to ATS → Download markdown**. The demo runs entirely on the
fake LLM and mock ATS, so there is nothing to configure.

Use a real model by setting `LLM_PROVIDER=openai` and `OPENAI_API_KEY` in
`backend/.env`.

## How it works

```
  Intake form ──▶ POST /api/drafts ──▶ job_drafts (status: intake)
                                           │
                     ┌─────────────────────┼──────────────────────┐
                     ▼                     ▼                      ▼
              POST .../draft        POST .../level        POST .../post
              LLMClient (fake/real)  rubric + LLM        AtsAdapter
                     │                     │                      │
                     ▼                     ▼                      ▼
              draft_versions        draft_versions         postings
              (kind=draft)          (kind=leveled)        (mock|workday)
```

- `LLMClient` protocol (`backend/app/services/llm.py`): `OpenAIClient` in
  production, `FakeLLMClient` for tests, CI and demos.
- `AtsAdapter` protocol (`backend/app/services/ats/base.py`): `MockAtsAdapter`,
  `WorkdayAdapter` (see `docs/workday-integration.md`).
- SQLite via SQLModel; `job_drafts` → `draft_versions` → `postings`.
- Prompts and the leveling rubric are data in the repo (`backend/app/prompts`,
  `backend/app/data/levels.json`), not database rows — diffable in PRs.

## What is verified, and what is not

Verified by CI on every push: `ruff` lint + format, **42 backend tests**
(intake validation, 404/409 rules, draft generation, leveling, export, mock +
Workday adapters, posting), and the frontend `tsc --noEmit`, **2 unit tests** and
`npm run build`.

Not claimed: no live-LLM accuracy figure (the CI model is a deterministic fake),
no live Workday run (the adapter is unit-tested against mocked HTTP only), and the
Playwright e2e journey is authored but not executed in CI (it needs browser
system libraries). Details and non-goals: [`docs/REVIEWERS.md`](docs/REVIEWERS.md).

## Repository layout

```
backend/app/         FastAPI app: models, schemas, api/, services/
backend/app/services/llm.py        LLMClient protocol + Fake + OpenAI clients
backend/app/services/ats/          AtsAdapter protocol + mock + workday + registry
backend/app/prompts/               draft + level prompt templates
backend/app/data/levels.json       role-family rubric (L2–L5)
backend/tests/                     42 tests, no external services
frontend/src/        React + TS: pages/, api/client.ts, lib/
frontend/e2e/        Playwright journey (create → generate → level → post)
docs/                api.md, sdlc.md, workday-integration.md, REVIEWERS.md, REBUILD.md
```

## Development

```bash
cd backend  && uv run pytest && uv run ruff check .
cd frontend && npm test && npx tsc --noEmit && npm run build
```

To reproduce the project from an empty directory, or verify a clone against
identical file hashes, follow [`docs/REBUILD.md`](docs/REBUILD.md).

Configuration lives in environment variables only — see `backend/.env.example`.
No keys, tokens or internal hosts are committed. The process is
issue → branch → PR → review → merge (see `docs/sdlc.md`).

## Not in v1

- Authentication and multi-user tenancy (bind to localhost for now).
- Editing generated text in the UI (regenerate instead).
- Recruiter-side approval workflow, compensation bands, PDF export.

## License

MIT — see [LICENSE](LICENSE).