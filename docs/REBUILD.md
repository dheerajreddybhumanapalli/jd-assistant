# JD Assistant — Rebuild Guide

This is the recipe for reproducing **JD Assistant** from scratch. It covers two paths:

1. **Restore a working copy** from this repository and verify it (section 2).
2. **Rebuild it from an empty directory** — the build order, contracts, environment and
   file manifest needed to recreate the same system without copying files (sections 3–6).

Everything here is derived from the tracked code on `main`. The default demo path needs
no API key, no network and no external services (SQLite, a deterministic fake LLM and a
mock ATS).

## 0. Snapshot

| Item | Value |
|---|---|
| Project | `jd-assistant` v0.1.0 — "Job Description Assistant" |
| Repository | `https://github.com/dheerajreddybhumanapalli/jd-assistant` |
| License | MIT (`LICENSE`) |
| Backend | FastAPI + SQLModel + Pydantic v2 + Pydantic Settings, SQLite |
| Frontend | React 19 + TypeScript + Vite (Vitest, Playwright e2e authored) |
| Python | 3.12 (`backend/.python-version`); packages pinned in `backend/uv.lock` (uv) |
| Node | 22 LTS; packages pinned in `frontend/package-lock.json` (npm) |
| Ports | backend `8000`, frontend `5173` (Vite proxies `/api` → `http://127.0.0.1:8000`) |
| Demo defaults | `LLM_PROVIDER=fake`, `ATS_PROVIDER=mock`, `DATABASE_URL=sqlite:///./jd.db` |
| Tracked files | 78 listed in the manifest (§6); this guide is excluded from the manifest |
| Verified offline | 42 backend tests, 2 frontend unit tests, ruff check/format, tsc, vite build |

Markers in this guide: `required` = the rebuild is equivalent only if it exists.

## 1. Prerequisites

- **Python 3.12** and [`uv`](https://docs.astral.sh/uv/getting-started/installation/)
  (the lockfile is `backend/uv.lock`).
- **Node.js 22** and npm (the lockfile is `frontend/package-lock.json`).
- Optional only: Playwright's Chromium (`npx playwright install --with-deps chromium`) for
  the e2e journey; an OpenAI-compatible API key for `LLM_PROVIDER=openai`.

## 2. Restore a working copy from this repository

```bash
git clone https://github.com/dheerajreddybhumanapalli/jd-assistant
cd jd-assistant

# backend
cd backend
cp .env.example .env          # .env is gitignored; never commit it
uv sync --frozen              # install exactly the locked dependencies
uv run uvicorn app.main:app --reload --port 8000

# frontend (second terminal)
cd ../frontend
npm ci
npm run dev                   # http://localhost:5173
```

With the `.env.example` defaults (`LLM_PROVIDER=fake`, `ATS_PROVIDER=mock`) the UI works
with no key: fill the intake form → **Create draft** → **Generate draft** → **Level for
role family** → **Post to ATS** → **Download markdown**. The backend creates
`backend/jd.db` on first start (SQLite, tables auto-created at startup).

The same three quality gates CI runs (section 2.4):

| Gate | Command | Expected |
|---|---|---|
| Backend lint | `cd backend && uv run ruff check .` | `All checks passed!` |
| Backend format | `cd backend && uv run ruff format --check .` | `38 files already formatted` |
| Backend tests | `cd backend && uv run pytest` | `42 passed` |
| Frontend types | `cd frontend && npx tsc --noEmit` | exit 0, no output |
| Frontend tests | `cd frontend && npm test` | `2 passed` (1 file) |
| Frontend build | `cd frontend && npm run build` | `dist/` written, exit 0 |

Optional poking without the UI:

```bash
curl -s localhost:8000/api/health     # {"status":"ok","app":"JD Assistant"}
curl -s localhost:8000/api/meta       # {"llm_provider":"fake","ats_provider":"mock"}
curl -s localhost:8000/api/levels     # {"families":[{"key":"engineering",...}, ...]}
```

## 3. Rebuild from an empty directory

Build in this order; each layer is usable and testable before the next one exists.

| # | Create | Why it comes here |
|---|---|---|
| 1 | `backend/pyproject.toml`, `backend/.python-version`, `backend/.env.example` | declare dependencies and Python; `uv lock` pins them |
| 2 | `backend/app/config.py` | every other module reads settings through `get_settings()` |
| 3 | `backend/app/db.py`, `backend/app/models.py`, `backend/app/schemas.py` | engine, tables, status enums, request/response models |
| 4 | `backend/app/services/llm.py`, `backend/app/prompts/`, `backend/app/services/drafting.py` | LLM protocol + fake + prompt; draft generation |
| 5 | `backend/app/data/levels.json`, `backend/app/services/leveling.py` | rubric data + leveled generation |
| 6 | `backend/app/services/export.py` | JSON payload + Markdown rendering + filename slug |
| 7 | `backend/app/services/ats/{base,mock,workday,registry}.py` | adapter contract, mock, Workday, selection from env |
| 8 | `backend/app/api/{deps,drafts,meta,exports,postings}.py`, `backend/app/main.py` | HTTP surface, error mapping, router wiring, lifespan |
| 9 | `backend/tests/` | 42 tests, all in-process, no network |
| 10 | `frontend/` | Vite React-TS app: types, client, two pages, unit tests, e2e |
| 11 | `.github/workflows/ci.yml`, `docs/`, README, LICENSE | gates and documentation |

The subsections below pin the contracts each step must satisfy. Names of modules, classes
and functions are load-bearing because the tests and imports use them.

### 3.1 Settings (`backend/app/config.py`)

`Settings(BaseSettings)` with `SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")`.
`get_settings()` is cached with `functools.lru_cache`. Fields and defaults:

| Field | Env var | Default | Notes |
|---|---|---|---|
| `app_name` | `APP_NAME` | `JD Assistant` | shown in `/api/health` and FastAPI title |
| `database_url` | `DATABASE_URL` | `sqlite:///./jd.db` | SQLite relative to backend cwd |
| `cors_origins` | `CORS_ORIGINS` | `http://localhost:5173` | comma-separated; `cors_origin_list` splits/strips |
| `llm_provider` | `LLM_PROVIDER` | `openai` | `fake` on demos/tests; `openai` needs a key |
| `openai_api_key` | `OPENAI_API_KEY` | `""` | required when provider is `openai` |
| `openai_model` | `OPENAI_MODEL` | `gpt-4o-mini` | sent as the Chat Completions model |
| `openai_base_url` | `OPENAI_BASE_URL` | `None` | optional OpenAI-compatible base URL |
| `ats_provider` | `ATS_PROVIDER` | `mock` | `mock` or `workday` |
| `workday_base_url` | `WORKDAY_BASE_URL` | `""` | tenant host, e.g. `https://wd2-impl-services1.workday.com` |
| `workday_tenant` | `WORKDAY_TENANT` | `""` | placeholder in docs is `acme` |
| `workday_client_id` | `WORKDAY_CLIENT_ID` | `""` | ISU API client |
| `workday_client_secret` | `WORKDAY_CLIENT_SECRET` | `""` | ISU API client |
| `workday_job_posting_url` | `WORKDAY_JOB_POSTING_URL` | `""` | tenant/version-specific Recruiting web-service URL |

`backend/.env.example` documents the same keys with demo values:
`DATABASE_URL=sqlite:///./jd.db`, `CORS_ORIGINS=http://localhost:5173`,
`LLM_PROVIDER=fake`, `OPENAI_API_KEY=`, `OPENAI_MODEL=gpt-4o-mini`, `OPENAI_BASE_URL=`,
`ATS_PROVIDER=mock`, and the five empty `WORKDAY_*` entries.

### 3.2 Database (`backend/app/db.py`, `backend/app/models.py`)

- `engine = create_engine(settings.database_url, connect_args={"check_same_thread": False} if sqlite else {})`.
- `create_db_and_tables()` calls `SQLModel.metadata.create_all(engine)`; it must run only
  after `app.models` is imported (the lifespan in `main.py` imports it at module load).
- `get_session()` yields a `Session(engine)`.
- IDs are `uuid4().hex`; timestamps are timezone-aware UTC (`datetime.now(timezone.utc)`).

Tables (SQLModel `table=True`):

| Table | Columns |
|---|---|
| `job_drafts` | `id` PK, `title`, `role_family`, `location`, `employment_type` (default `full_time`), `seniority_hint` nullable, `team_context` (default `""`), `must_haves`/`nice_to_haves` (JSON lists), `responsibilities_raw` (default `""`), `status` (default `intake`), `created_at`, `updated_at` |
| `draft_versions` | `id` PK, `draft_id` FK→`job_drafts.id` indexed, `kind` (`draft`\|`leveled`), `content` (JSON object), `model` nullable, `prompt_version` (default `"v1"`), `created_at` |
| `postings` | `id` PK, `draft_id` FK indexed, `version_id` FK→`draft_versions.id`, `provider`, `external_id` nullable, `payload` (JSON), `status` (default `pending`), `error` nullable, `created_at` |

Enums: `DraftStatus` = `intake`, `drafted`, `leveled`, `posted`; `VersionKind` = `draft`,
`leveled`; `PostingStatus` = `pending`, `posted`, `failed`.

### 3.3 Request/response schemas (`backend/app/schemas.py`)

- `EmploymentType = Literal["full_time", "part_time", "contract", "internship"]`.
- `DraftCreate`: `title` 3–120, `role_family` 2–40, `location` 2–120, `employment_type`
  (default `full_time`), `seniority_hint` ≤80 optional, `team_context` ≤2000 (default
  `""`), `must_haves` ≤15 items, `nice_to_haves` ≤15, `responsibilities_raw` ≤8000.
- `DraftUpdate`: all fields optional (same bounds); only sent fields change.
- `DraftContent`: `summary` 40–2000, `responsibilities` 3–12 strings, `requirements` 3–12
  strings, `nice_to_haves` 0–12 (default `[]`).
- `LeveledContent(DraftContent)` adds `level` 1–10, `level_rationale` 40–2000, `gaps` ≤12,
  `changes` ≤12.
- `LevelRequest`: `role_family: str | None`, `target_level: str | None`.
- Read models (`DraftRead`, `VersionRead`, `PostingRead`) mirror the table columns and use
  `ConfigDict(from_attributes=True)`.

### 3.4 HTTP API (`backend/app/api/`, wired in `main.create_app()`)

| Method & path | Behaviour |
|---|---|
| `GET /api/health` | `200 {"status":"ok","app":<app_name>}` |
| `GET /api/meta` | `{"llm_provider":..., "ats_provider":...}` from settings |
| `GET /api/levels` | `{"families":[{key,label,levels:[{key,label}]}]}` from `leveling.load_families()` |
| `POST /api/drafts` | validate `DraftCreate`, insert `JobDraft`, `201` |
| `GET /api/drafts` | list drafts newest `created_at` first |
| `GET /api/drafts/{id}` | draft or `404 {"detail":"draft <id> not found"}` |
| `PATCH /api/drafts/{id}` | only while `status == intake`, else `409` ("intake fields are locked once a draft has been generated"); updates `updated_at` |
| `POST /api/drafts/{id}/draft` | `409` if `posted` ("cannot regenerate a posted draft"); calls `generate_draft`; saves `VersionKind.DRAFT` with `PROMPT_VERSION`; sets status `drafted`; `201 VersionRead`; LLM failure → `502` |
| `GET /api/drafts/{id}/versions` | versions newest first (404 if draft missing) |
| `POST /api/drafts/{id}/level` | requires `status in (drafted, leveled)` and a latest version, else `409` ("generate a draft before leveling it"); unknown family or target level → `422`; saves `VersionKind.LEVELED`; sets status `leveled`; `201`; LLM failure → `502` |
| `GET /api/drafts/{id}/export?format=json\|markdown` | default `markdown`; `409` ("nothing to export yet") if no version; attachment filename `<slug>.<json\|md>`; `application/json` or `text/markdown; charset=utf-8` |
| `POST /api/drafts/{id}/post` | `409` ("nothing to post yet") if no version; inserts `Posting` `pending` with `job_payload`; on `AtsError` marks posting `failed` with `error` and returns `502 {"detail":"<provider>: <error>"}`; on success stores `external_id`, posting `posted`, draft `posted`; `201 PostingRead` |
| `GET /api/drafts/{id}/postings` | postings newest first |

Status flow: `intake → drafted → leveled → posted`. `PATCH` only in `intake`; regeneration
blocked in `posted`; leveling needs an existing version; posting needs an existing version.

`main.create_app()`: FastAPI(title=`app_name`, lifespan creates tables), CORS from
`cors_origin_list` (`allow_credentials`, all methods/headers), an exception handler that
maps `LLMError` to `502 {"detail": str(exc)}`, routers in order `drafts`, `meta`, `exports`,
`postings`, and module-level `app = create_app()`. Router prefixes: `/api/drafts` for
drafts/exports/postings, `/api` for meta. Dependencies in `api/deps.py`: `get_llm()` →
`build_llm(get_settings())`, `get_ats_adapter()` → `build_ats_adapter(get_settings())`.

### 3.5 LLM contract (`backend/app/services/llm.py`, `services/openai_client.py`)

- `LLMError(RuntimeError)`; `LLMOutputError(LLMError)` for unusable model output.
- `LLMClient` protocol: `model` property (`str`) and
  `complete_json(self, *, system: str, user: str) -> dict[str, Any]`.
- `FakeLLMClient`: deterministic, `model = "fake"`; dispatches on task markers in the
  system prompt: `"DRAFTING_TASK" in system` → `FAKE_DRAFT`, `"LEVELING_TASK" in system`
  → `FAKE_LEVELED`, otherwise raises `LLMError`. Records `(system, user)` pairs in `calls`.
  `FAKE_DRAFT` has a summary starting `"Fake summary for a role that builds reliable
  services..."`, 4 responsibilities, 3 requirements, 2 nice-to-haves; `FAKE_LEVELED` adds
  `level: "L3"`, a rationale tagged `"Fake rationale: ..."`, one gap, two changes.
- `build_llm(settings)`: `LLM_PROVIDER=fake` → `FakeLLMClient()`; anything else →
  `OpenAIClient(api_key=..., model=..., base_url=...)`.
- `OpenAIClient` (in `services/openai_client.py`): constructor raises `LLMError` if
  `api_key` is empty; `model` property returns the configured model; `complete_json` calls
  Chat Completions with `temperature=0.2`, `response_format={"type":"json_object"}`,
  system+user messages, default timeout 60s. Non-JSON → `LLMOutputError`; JSON that is not
  an object → `LLMOutputError`.

### 3.6 Prompts and generation (`backend/app/prompts/`, `services/drafting.py`, `services/leveling.py`)

- Prompt files are read from `backend/app/prompts/` with UTF-8. `draft_jd.md` starts with
  `<TASK>DRAFTING_TASK</TASK>`; `level_jd.md` starts with `<TASK>LEVELING_TASK</TASK>`.
  (The markers are the contract with `FakeLLMClient`.)
- `draft_jd.md` asks for raw JSON with `summary`, `responsibilities`, `requirements`,
  `nice_to_haves`; bans inventing tools/teams/metrics, salary/company/visa boilerplate,
  gendered language and clichés.
- `level_jd.md` asks for the draft fields plus `level`, `level_rationale`, `gaps`,
  `changes`; `level` must be a key from the supplied rubric; never invent a level;
  don't change title/location/employment type.
- `drafting.py`: `PROMPT_VERSION = "draft.v1"`, `SYSTEM_PROMPT = load_prompt("draft_jd.md")`,
  `build_user_prompt(draft)` emits labeled lines (title, role family, location, employment
  type, seniority hint or "not specified", team context or "not specified", bulleted
  must-haves and nice-to-haves, raw responsibilities or "none provided").
  `generate_draft(draft, llm)` calls `llm.complete_json(system=SYSTEM_PROMPT, user=...)`,
  validates `DraftContent`; `ValidationError` → `LLMOutputError`.
- `leveling.py`: `PROMPT_VERSION = "level.v1"`; `load_families()` (lru_cached) parses
  `backend/app/data/levels.json` into frozen dataclasses `Level(key, label, scope,
  expectations)` / `RoleFamily(key, label, levels)`; `get_family(key)` raises `KeyError`
  with the valid keys; `rubric_block(family)` prints family label then per level its
  `key label`, `scope:` and `expectation:` lines; `build_system_prompt(family,
  target_level)` appends `## Rubric` and either the requested target level line or "no
  target level supplied"; `build_user_prompt(draft, base)` includes title, seniority hint,
  team context and `base.model_dump_json(indent=2)`; `generate_leveled(draft, base,
  family, target_level, llm)` validates `LeveledContent`, and if a target level was given
  pins `level` to it (adding a change note when the model chose differently), then
  verifies the final level exists in the family rubric or raises `LLMOutputError`.
- `levels.json`: `{"version":"2026.12","families":[...]}` with families `engineering`
  (L2 Software Engineer → L5 Principal Software Engineer), `product` (Product Manager →
  Principal Product Manager), `design` (Product Designer → Principal Designer) and `data`
  (Data Analyst → Principal Data Scientist). Every level has `key` (L2–L5), `label`,
  `scope` (one paragraph) and `expectations` (three outcome-oriented bullets).

### 3.7 Export contract (`backend/app/services/export.py`)

- `slugify(value)`: lowercase, runs of non `[a-z0-9]` become `-`, trim `-`, fallback
  `job-description`.
- `export_filename(draft, ext)` → `<slug>.<ext>`.
- `job_payload(draft, version, content)`: keys `source` (`"jd-assistant"`), `draft_id`,
  `version_id`, `title`, `role_family`, `location`, `employment_type`, `level` (`null` for
  unleveled), `summary`, `responsibilities`, `requirements`, `nice_to_haves`.
- `render_markdown(draft, content)`: `# <title>`, optional `**Level:** <level>`,
  `**Location:**`, `**Employment type:**` (labels Full time / Part time / Contract /
  Internship), then sections `## About the role`, `## Responsibilities`,
  `## Requirements`, and `## Nice to have` only when non-empty; ends with a newline.
- JSON export is `json.dumps(payload, indent=2)`; Markdown is the rendered document.

### 3.8 ATS contract (`backend/app/services/ats/`)

- `base.py`: `AtsError(RuntimeError)`; subclasses `AtsNotConfigured`, `AtsAuthError`,
  `AtsRequestError`; `@dataclass(frozen=True) AtsPostResult(external_id: str)`;
  `AtsAdapter` protocol with `name: str` and `post_job(payload: dict) -> AtsPostResult`.
- `mock.py`: `MockAtsAdapter`, `name = "mock"`, keeps every payload in `self.posted`,
  returns `external_id = "MOCK-" + uuid4().hex[:8].upper()`.
- `workday.py`: `build_job_posting_xml(payload)` builds an XML envelope with
  `xmlns="urn:com.workday/bsvc"`, `<Job_Title>`, `<Location>`, `<Job_Description>` with
  Summary / Responsibilities / Requirements / Nice_To_Haves lists (all values escaped);
  `extract_external_id(response)` reads JSON keys `job_posting_id`, `id`,
  `Job_Requisition_ID`, then XML `<Job_Posting_ID>` / `<Job_Requisition_ID>`, else raises
  `AtsRequestError`; `WorkdayAdapter.name = "workday"` requires `base_url`, `tenant`,
  `client_id`, `client_secret`, `job_posting_url` (otherwise `AtsNotConfigured` on use),
  posts basic-auth `grant_type=client_credentials&scope=System` to
  `{base_url}/ccx/oauth2/{tenant}/token`, caches `access_token`, then posts the XML to
  `job_posting_url` with `Authorization: Bearer <token>` and `Content-Type: application/xml`;
  401 → `AtsAuthError`, other ≥400 → `AtsRequestError`; default timeout 30s.
- `registry.py`: `ATS_PROVIDER=mock` → `MockAtsAdapter()`, `workday` → `WorkdayAdapter(...)`
  from settings, unknown value → `ValueError`.

### 3.9 Frontend (`frontend/`)

- Scaffold: Vite React-TS (`vite.config.ts` uses `@vitejs/plugin-react` and
  `defineConfig` from `vitest/config`; dev server port `5173`; proxy `/api` →
  `http://127.0.0.1:8000`; Vitest environment `jsdom`, includes
  `src/**/*.{test,spec}.{ts,tsx}`). Scripts: `dev`, `build` (`tsc -b && vite build`),
  `lint` (`oxlint`), `preview`, `test` (`vitest run`), `e2e` (`playwright test`).
- `src/types.ts`: mirrors the API (`DraftStatus`, `JobDraft`, `DraftContent`,
  `LeveledContent`, `DraftVersion`, `Posting`, `DraftCreatePayload`, `RoleFamilySummary`).
- `src/api/client.ts`: `BASE = import.meta.env.VITE_API_BASE ?? ""`; fetch wrapper adds
  JSON content type and throws `Error(`${status} ${body}`)`; functions `createDraft`,
  `getDraft`, `listVersions`, `startDraft`, `levelDraft(id, targetLevel?)`, `postDraft`,
  `listFamilies`, and `exportUrl(id, format)` building
  `${BASE}/api/drafts/${id}/export?format=${format}`.
- `src/lib/parseLines.ts`: split on newline or comma, trim, drop blanks; unit-tested in
  `parseLines.test.ts` (2 tests).
- Routes (`App.tsx`, react-router): `/` → `IntakePage`; `/drafts/:draftId` → `WorkspacePage`.
- `IntakePage`: form for title, role family (select fed by `/api/levels`, default
  `engineering`), location, employment type, seniority hint, team context, must-haves,
  nice-to-haves (textarea→`parseLines`), raw responsibilities; submit creates the draft
  and navigates to `/drafts/<id>`.
- `WorkspacePage`: loads draft + versions; buttons **Generate draft** (disabled when
  posted), **Level for role family** (disabled without versions or when posted), **Post to
  ATS**; links **Download markdown** / **Download JSON**; renders level + rationale,
  Summary, Responsibilities, Requirements, Nice to have, Level gaps; success line
  `Posted as <external_id>`.
- `e2e/journey.spec.ts` + `playwright.config.ts`: full journey (create → generate → level
  → post → download `senior-backend-engineer.md`); Playwright starts the backend with
  `LLM_PROVIDER=fake ATS_PROVIDER=mock DATABASE_URL=sqlite:///./e2e.db` (removing
  `e2e.db` first) on port 8000 and the Vite dev server on 5173, Chromium, traced on
  failure. Not run in CI — needs browser system libraries.

### 3.10 CI (`.github/workflows/ci.yml`)

Triggers: push to `main` and pull requests; concurrency group `ci-<ref>`,
cancel-in-progress. Two jobs on `ubuntu-latest`:

- `backend` (defaults working-directory `backend`): checkout, `astral-sh/setup-uv@v5`
  with cache, `uv sync --frozen`, `uv run ruff check .`, `uv run ruff format --check .`,
  `uv run pytest`.
- `frontend`: checkout, detects `frontend/package.json`; when present — Node 22 with npm
  cache on `frontend/package-lock.json`, `npm ci`, `npx tsc --noEmit`,
  `npm test -- --passWithNoTests`, `npm run build`, all in `frontend/`.

### 3.11 Tests (`backend/tests/`)

- `conftest.py` sets `DATABASE_URL=sqlite://`, `LLM_PROVIDER=fake`, `ATS_PROVIDER=mock`
  **before** importing the app, then provides: an in-memory SQLite engine (`StaticPool`,
  `check_same_thread=False`) with tables created; `client_factory(llm=None)` → `TestClient`
  overriding `get_session` with that engine and `get_llm` with the supplied client or
  `FakeLLMClient()`; `client` fixture; overrides cleared after each test.
- `factories.py`: `DRAFT_PAYLOAD` (Senior Backend Engineer, engineering, Remote (US),
  full_time, senior, billing team context, 3 must-haves, 1 nice-to-have, raw
  responsibilities) and `create_draft(client, **overrides)` asserting `201`.
- Test modules (42 tests total, no external services): `test_health.py`,
  `test_drafts_api.py`, `test_drafting.py`, `test_levels_rubric.py`, `test_leveling.py`,
  `test_export.py`, `test_ats_mock.py`, `test_workday_adapter.py`, `test_llm_client.py`,
  `test_postings_api.py`.
- `test_llm_client.py` covers `OpenAIClient` against a mocked OpenAI SDK (no network).
  `test_workday_adapter.py` uses `httpx.MockTransport` with base
  `https://wd2-impl-services1.workday.com` and tenant `acme` (public sample URL).

### 3.12 Documentation and repo files

- `README.md` (problem, quickstart, architecture diagram, verified-vs-not, layout),
  `docs/api.md` (endpoint table and status flow), `docs/sdlc.md` (issue → branch → TDD →
  PR → review → merge), `docs/workday-integration.md` (live prerequisites, switches),
  `docs/REVIEWERS.md` (the 60-second path and honest gaps), `docs/screenshots/{intake,
  workspace}.png`, `LICENSE` (MIT), `.github/{ISSUE_TEMPLATE/feature.yml,
  pull_request_template.md, REPO_METADATA.md}`.

## 4. Environment variables

Copy `backend/.env.example` to `backend/.env` and edit; never commit `.env`.

| Variable | Demo value | Live value |
|---|---|---|
| `DATABASE_URL` | `sqlite:///./jd.db` | any SQLAlchemy URL |
| `CORS_ORIGINS` | `http://localhost:5173` | comma-separated allowed origins |
| `LLM_PROVIDER` | `fake` | `openai` |
| `OPENAI_API_KEY` | empty | secret from your provider |
| `OPENAI_MODEL` | `gpt-4o-mini` | any chat model |
| `OPENAI_BASE_URL` | empty | optional for OpenAI-compatible endpoints |
| `ATS_PROVIDER` | `mock` | `workday` |
| `WORKDAY_BASE_URL` | empty | e.g. `https://wd2-impl-services1.workday.com` |
| `WORKDAY_TENANT` | empty | tenant name (docs show `acme`) |
| `WORKDAY_CLIENT_ID` | empty | ISU API client id |
| `WORKDAY_CLIENT_SECRET` | empty | ISU API client secret |
| `WORKDAY_JOB_POSTING_URL` | empty | tenant/version-specific Recruiting URL |
| `APP_NAME` | unset (`JD Assistant`) | optional display name |

## 5. Rebuild verification checklist

1. `cd backend && uv sync --frozen` succeeds and `git diff --exit-code backend/uv.lock`
   is clean.
2. `uv run ruff check .` → `All checks passed!`; `uv run ruff format --check .` → all
   files formatted.
3. `uv run pytest` → `42 passed`.
4. `cd frontend && npm ci && npx tsc --noEmit && npm test && npm run build` → 2 tests
   pass, `dist/` built.
5. `uv run python -c "from app.main import app"` imports without network calls.
6. Start both servers per §2 and walk create → generate → level → post → download; with
   the demo defaults the posting id starts with `MOCK-` and the download is
   `senior-backend-engineer.md`.
7. Manifest check (§6): every listed file's SHA-256 and byte size match.

## 6. File manifest

Every other tracked file at the commit that introduced this guide, byte-for-byte (UTF-8,
LF or binary content as stored by git). Lockfiles are included so dependency resolution is
pinned. Verify with:

```bash
python3 - <<'PY'
import hashlib, re
from pathlib import Path

text = Path("docs/REBUILD.md").read_text(encoding="utf-8")
rows = re.findall(r"^\| `([^`]+)` \| (\d+) \| `([0-9a-f]{64})` \|$", text, re.M)
bad = [p for p, n, h in rows
       if len(Path(p).read_bytes()) != int(n)
       or hashlib.sha256(Path(p).read_bytes()).hexdigest() != h]
print(f"checked {len(rows)} files; mismatches: {len(bad)}")
for p in bad:
    print("  MISMATCH", p)
PY
```

| File | Bytes | SHA-256 |
| --- | ---: | --- |
| `.github/ISSUE_TEMPLATE/feature.yml` | 429 | `cb6f5860e80e4e0849288a6986d6e99c1b3e1ad7ea240cdc3b834a9d6a3c37ec` |
| `.github/REPO_METADATA.md` | 1249 | `768b62020893e5955348528efa58cb2254271e049990362282c0fbef06d4bc82` |
| `.github/pull_request_template.md` | 330 | `4a984ee433b7b134c4495cfbc74f3c62a332d6274d6633934e36d2e487ae2211` |
| `.github/workflows/ci.yml` | 1367 | `d03e21cc99b6af705fb0563534726cae359e89901661afef58eb617e06af1c06` |
| `.gitignore` | 262 | `377b4487d8cc94da12210ce82c0a117779d45231dd255ab29d032aa8d96af8d7` |
| `LICENSE` | 1076 | `144178bf4a72b2064735d36b8e19c633e959d9c2430a268246bed332c3805134` |
| `README.md` | 5852 | `bb2ec62e8846a42f62ca9ca3226156f84c8f837ed5406b4fb0e819803314acd7` |
| `backend/.env.example` | 296 | `333c141a6c5018cbaecc5cadf2399de78d8af96b2854509d9a873912ed9d0ca7` |
| `backend/.python-version` | 5 | `7b55f8e67b5623c4bef3fa691288da9437d79d3aba156de48d481db32ac7d16d` |
| `backend/app/__init__.py` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `backend/app/api/__init__.py` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `backend/app/api/deps.py` | 338 | `d9fa7b04585518caf5db117d60e3b1899448699459ff149b2f1b0183685f87b1` |
| `backend/app/api/drafts.py` | 5588 | `c5bf9e0af77319ba2744b92a70145f835412291b7d19b8ead3c68e208fde40f8` |
| `backend/app/api/exports.py` | 1355 | `52d378191b5a393edc6cf95a341f8aa13fdcb3a7b1ef77b5e829788ca4dada45` |
| `backend/app/api/meta.py` | 686 | `92ba875f268c3f58d1851de17c9ff85220a0081af9c6a6ff348e0097e0494e20` |
| `backend/app/api/postings.py` | 2187 | `605908fd0bf4c90608648977be29f933b9edfb3e99d123ae37bbbbb0a1c54f46` |
| `backend/app/config.py` | 912 | `6be6b7cd4da89a20e93fa057e93c27b4c122437e2fc82cbca96c10f4786e54a6` |
| `backend/app/data/levels.json` | 7645 | `e2afd7dc08ccff41d2029f9b9e248b011b830bb3a66092f3461155c5fea4a04b` |
| `backend/app/db.py` | 573 | `c123dae49745d5ca146b973c8263f10b41516188200895d97b48cda61004d8f0` |
| `backend/app/main.py` | 1458 | `244223d31800b297ef7a4171db82c44fce229506340700c710e8102a417b203d` |
| `backend/app/models.py` | 2167 | `7bd4c4a24595d17383bc7ffc7d3012f9ab954169e8c07154787e7ac30d40f9d1` |
| `backend/app/prompts/draft_jd.md` | 1094 | `92540f5ec6784d955756609f79509f0c6ec83f1545b45f61084774f411fd45af` |
| `backend/app/prompts/level_jd.md` | 1247 | `85a6083ace48e7785f73f4e5235a2482d7c88f175d5eba4adf72cc6312b7b299` |
| `backend/app/schemas.py` | 3076 | `c9312a8f2d803d3c4438400d6de9a8f1746416bd787c842da61a1ae994e690a6` |
| `backend/app/services/__init__.py` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `backend/app/services/ats/__init__.py` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `backend/app/services/ats/base.py` | 612 | `96050070928c83ebd06d09956c1612bb7fd479c763f13c0b46a54465d956b497` |
| `backend/app/services/ats/mock.py` | 474 | `7f02ce4d5601edae8d4d64e68c9bafb678ca0f9edbefecd6d6b08abc2b8e4b47` |
| `backend/app/services/ats/registry.py` | 726 | `2063a73f742447fe005c59e05c4c7bd5d8b1f2b78d86f5966e229daac159ebb3` |
| `backend/app/services/ats/workday.py` | 4624 | `33a728bcd16c669125ef80ee95193f94cc3bba1b8a346b9dcb6437dbc97c9093` |
| `backend/app/services/drafting.py` | 1402 | `f4ef67685b081988de8cd95fce0772df7e7706fcf47da453eeaa4faa1be22081` |
| `backend/app/services/export.py` | 1973 | `85aff86f12294fdd79db8fadf99f513c300403b196296e8869a4686e387cba51` |
| `backend/app/services/leveling.py` | 3826 | `4e94f15d0ee78c86bc8a1370b673b28835ba79149f88cebe24f068ab960b7bb7` |
| `backend/app/services/llm.py` | 2860 | `d80f0e940a766f4837628c5e131c3c6e62edaf2e41cea0ddd6d8079c405f7887` |
| `backend/app/services/openai_client.py` | 1343 | `450823c39397271107cddf5507053a4080293e1328f68d6ed3e2d7e43cc6db67` |
| `backend/pyproject.toml` | 693 | `da0c635df6140d95f998ea964b7006944820cbc35225fe105bd465ea2b20a94d` |
| `backend/tests/__init__.py` | 0 | `e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855` |
| `backend/tests/conftest.py` | 1425 | `28089e0e4ca16ef01f746ec175d29b30ec1af708595358fa92e8df6ae4489cc4` |
| `backend/tests/factories.py` | 715 | `8cc8973e35cb4c841cf35113275ae65a41634a07768df60f7ecad6650f03a2c2` |
| `backend/tests/test_ats_mock.py` | 429 | `7fcf978d4e04079058720c6f9500622b7a659fd3681a4caac740953c31ad70f6` |
| `backend/tests/test_drafting.py` | 1068 | `a05d54ab43e3c9070a7cd728931f9d755201015b44459ffacdad6dc0fbcfceba` |
| `backend/tests/test_drafts_api.py` | 3939 | `67a00a66c54e4fd714064ce5cfde347c20406c19a2fed3fcd43879ebb509f3f5` |
| `backend/tests/test_export.py` | 2850 | `024b4cd14517dfe72d35bd9ac3ed3b356a33f8d15e26d37a376bd4bb109bdf91` |
| `backend/tests/test_health.py` | 299 | `8e4169352cc968a788af006c6391c0b1e65f597d3817bae4f9fbbe3384787ae3` |
| `backend/tests/test_leveling.py` | 1313 | `780ca8ce130f38c1cd193bd1ca1b8c01dc35bc489161652ba2afcef6ebbc35c5` |
| `backend/tests/test_levels_rubric.py` | 783 | `35d809b15cf065183917563d62d3d1649a3ccf33f7392b9cde161fef9fa57d1d` |
| `backend/tests/test_llm_client.py` | 1979 | `65a36cba39304504c0f55bbc5eb538aa551bce7409632628690c9d20bff03c73` |
| `backend/tests/test_postings_api.py` | 2193 | `3429fdf8c648ed061e4670183cbf6e32296f23976167a04390bc826a4b0bab03` |
| `backend/tests/test_workday_adapter.py` | 3301 | `900d61114e1236bfe6e690d4c4e3da2cbb009d5069ad9af379f8d2485ab069a5` |
| `backend/uv.lock` | 221502 | `cd34268b92b6958a55562a29083ae3793c58d401be02ca135001012771ef992a` |
| `docs/REVIEWERS.md` | 4688 | `9e75147974eb5056c52bcc3b878b403452fc6225e8c5e855ae10e1128e4aead2` |
| `docs/api.md` | 1546 | `7d0d2ead289418a95215adf4982e0251b3e222fb4492fecd45e10c3540c3d267` |
| `docs/screenshots/intake.png` | 121762 | `0f67d7e4ee8271adeee37bedcdea8c2aad9e7911e369d2949d6cf6fab2b210f8` |
| `docs/screenshots/workspace.png` | 247154 | `d2f9fa226154378c189fe0af85bb73ffbdf67ba90327654435e662e918d20574` |
| `docs/sdlc.md` | 740 | `575b6337ab480560ac58b2db6f02f719d5271373fe6d8e0096c03a3f6701f64e` |
| `docs/workday-integration.md` | 1692 | `72c94b21cb4143ba763c528641932696dbd27cdf55384322486f81c72aea515d` |
| `frontend/.gitignore` | 316 | `126c78708caa7a53b54ec8bca8b704dde7be76f62e4fe4f5e2d60ef9a97c2792` |
| `frontend/.oxlintrc.json` | 245 | `b4d344818a1e1bf43997e4744a9153c8eef770c98b58229cd86363dabb85ded4` |
| `frontend/README.md` | 1267 | `d1d4f9154171d92bcd53e85760f3453ad592e2625b2194e5f618c40630731e40` |
| `frontend/e2e/journey.spec.ts` | 1295 | `b99b51e2fe9a0fd4b9f120fe90d5055adbf5fa1a13665fedebb0d6d8f0b78c5b` |
| `frontend/index.html` | 502 | `72666ca62993f38807e174a155432ba5a0eeae2c17666ceff95f61feeb18ea08` |
| `frontend/package-lock.json` | 91042 | `4b6fe45c2a40a2dea676ee2943acab3aa30a0520129a9742f1b644c75e6589fe` |
| `frontend/package.json` | 784 | `87c7bbd56dcf2a3eb15c8d9fcab35d93026e8ccb29f598ac6b84c7f5fcf82d29` |
| `frontend/playwright.config.ts` | 749 | `8ecd24e3f5aa1ba591e19a0ea959482292d944f67a68ce352bca570c2c5e65dd` |
| `frontend/public/favicon.svg` | 310 | `4282e7384e4257cbde85c40179badfc08f2739c2ea665a93f1f5f2596e6aedd4` |
| `frontend/src/App.tsx` | 649 | `61eee84653ec8a8634f4d04acba064712b1dc088bd6287a61d2f10782e82ce32` |
| `frontend/src/api/client.ts` | 1519 | `7b028cf0e6238eb19e1d368bf1036be62a26193759f12f254c9434730874eebe` |
| `frontend/src/lib/parseLines.test.ts` | 444 | `c44ac13e0fc73030b028e248d8a989d3cad4d8eefc85aeb321406f2b3cae6b4b` |
| `frontend/src/lib/parseLines.ts` | 162 | `8ec9549a0d490432bf6a5517de2a57b5386fa26a799fc3dac9392483b07f06d8` |
| `frontend/src/main.tsx` | 238 | `c5c00832a0ba53a4c620f0c4ffc6ad69a8cb75bce0f7804ea972747dd32b7d37` |
| `frontend/src/pages/IntakePage.tsx` | 4400 | `42d887bfc7d232c75bb19a47dbfc0540b63b410e72c9af74d725d693822203f6` |
| `frontend/src/pages/WorkspacePage.tsx` | 4169 | `19d05d7f6539badee9ef7d622d4a25fa195896477879f48b3582c8e71e5c25b4` |
| `frontend/src/styles.css` | 1616 | `60e44c6fe8741f42dd067e83ed999072a1652e0f10782203a037705c770ecebd` |
| `frontend/src/types.ts` | 1563 | `2c0dfec3a55b1f2a550e93e5ea813e43bd81e360578fcaee882fac2bc4efb8aa` |
| `frontend/tsconfig.app.json` | 655 | `8e5d12ba330e7d86409edec74b95451e0db22ee09b9426c94b5bf817571eddb0` |
| `frontend/tsconfig.json` | 119 | `770b4140bbb581e2dfd9ea9946ffc9c75a1d86ba7d2db5f77c83e37cbdf9d808` |
| `frontend/tsconfig.node.json` | 558 | `d366cc0827139db39c61815f22491bbfda56c654354a42ad7795143d314e45e8` |
| `frontend/vite.config.ts` | 314 | `916bb55dff1932e36a2da7d6c3c413ee404ff6431cb70deaadc0a6835d3f2621` |

## 7. Deliberately out of scope

- Authentication and multi-user tenancy (bind to localhost).
- Editing generated text in the UI (regenerate instead; history stays in `draft_versions`).
- Recruiter approval workflow, compensation bands, PDF export.
- A live Workday tenant run (adapter is unit-tested against mocked HTTP only) and live
  LLM quality figures (CI uses the deterministic fake).
- The Playwright journey in CI (authored, run locally).
