# Reviewer's guide

This is a portfolio project: a tool that takes a hiring manager's bullet points and
returns a leveled, postable job description. This page is the fastest way to judge
it — what to run, what to read, and what is genuinely implemented versus not.

## 60-second path

```bash
git clone https://github.com/dheerajreddybhumanapalli/jd-assistant
cd jd-assistant

# backend — no API key needed (LLM_PROVIDER=fake)
cd backend
cp .env.example .env
uv sync
uv run pytest -q          # 42 tests, no services, no network

# frontend
cd ../frontend
npm install
npm test                  # 2 tests
npx tsc --noEmit && npm run build
```

Then run the app with nothing installed (no Postgres, no Redis, no LLM key):

```bash
# terminal 1
cd backend && uv run uvicorn app.main:app --reload --port 8000
# terminal 2
cd frontend && npm run dev
```

Open http://localhost:5173, fill the form, and click through
**Generate draft → Level for role family → Post to ATS → Download markdown**.

## What to read, in order

1. `backend/app/models.py` — the whole domain: `JobDraft`, `DraftVersion`,
   `Posting` and the `intake → drafted → leveled → posted` status flow.
2. `backend/app/api/drafts.py` — the endpoints and the 404/409/422/502 rules that
   make the state machine explicit.
3. `backend/app/services/llm.py` — the `LLMClient` protocol, `FakeLLMClient` and
   `OpenAIClient`. The fake is what CI and the demo run on.
4. `backend/app/services/leveling.py` + `backend/app/data/levels.json` — how a JD
   is re-leveled against a role-family rubric, with rationale, gaps and changes.
5. `backend/app/services/ats/base.py` + `mock.py` + `workday.py` — the adapter
   contract and the two implementations.
6. `frontend/src/pages/WorkspacePage.tsx` — the whole user journey in one screen.
7. `backend/tests/` — 42 tests, no external services; `frontend/e2e/journey.spec.ts`
   is the full browser journey.

## What is genuinely implemented

| Capability | Where | Verified by |
|---|---|---|
| Draft / version / posting modelling + status flow | `backend/app/models.py` | `test_drafts_api.py` |
| Intake validation, 404/409 rules | `backend/app/api/drafts.py` | `test_drafts_api.py` |
| LLM-backed JD generation, schema-validated | `backend/app/services/drafting.py` | `test_drafting.py`, `test_llm_client.py` |
| Role-family rubric (L2–L5) + loader | `backend/app/data/levels.json`, `services/leveling.py` | `test_levels_rubric.py`, `test_leveling.py` |
| Markdown / JSON export | `backend/app/services/export.py` | `test_export.py` |
| Pluggable ATS adapters (mock + workday) | `backend/app/services/ats/` | `test_ats_mock.py`, `test_workday_adapter.py` |
| Posting persisted, status → posted, 502 on failure | `backend/app/api/postings.py` | `test_postings_api.py` |
| Two-screen React UI (intake + workspace) | `frontend/src/pages/` | `npm test`, `npm run build` |
| CI (ruff + pytest + tsc + vitest + build) | `.github/workflows/ci.yml` | GitHub Actions |

## What is deliberately not claimed

- **No live-LLM accuracy figure.** The CI and demo model is a deterministic
  `FakeLLMClient`; `OpenAIClient` is covered by unit tests with a mocked SDK, but
  no success-rate or quality claim is made for a real model.
- **No live Workday run.** `WorkdayAdapter` is implemented and unit-tested against
  mocked HTTP (token flow, XML escaping, error mapping), but has never run against
  a real tenant. See `docs/workday-integration.md`.
- **The Playwright e2e journey is authored but not executed in CI.** It needs
  browser system libraries that the CI sandbox does not install; run
  `npx playwright install --with-deps chromium && npm run e2e` locally to exercise
  it.
- **No authentication.** Anyone who can reach the port can create and post drafts.
  Bind to localhost; add auth before any network exposure.
- **No editing of generated text.** Regenerate instead; history is kept in
  `draft_versions` but the UI shows only the newest.

## Design decisions worth arguing about

- **Prompts and rubric are data, not database rows.** They live in
  `backend/app/prompts` and `backend/app/data/levels.json`, so they are diffable in
  PRs and need no admin UI.
- **Every model response is Pydantic-validated and mapped to HTTP 502.** Failure is
  explicit rather than a half-rendered page; the trade-off is a retry for the user.
- **The ATS is an adapter, not a branch.** `mock` ships today; `workday` slots in
  behind the same protocol, so the product is usable before credentials exist.
- **Synchronous LLM/ATS calls inside the request** (60s/30s timeouts). No queue — a
  slow model shows a spinner, not a broken UX; revisit only if latency bites.