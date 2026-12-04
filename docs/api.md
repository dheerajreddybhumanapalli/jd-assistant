# API

Base URL: `http://127.0.0.1:8000`. All bodies are JSON.

| Method | Path | Purpose | Success |
| --- | --- | --- | --- |
| GET | `/api/health` | liveness | 200 `{"status":"ok","app":"JD Assistant"}` |
| GET | `/api/meta` | configured providers | 200 `{"llm_provider":"…","ats_provider":"…"}` |
| GET | `/api/levels` | role families + levels | 200 `{"families":[…]}` |
| POST | `/api/drafts` | create intake | 201 draft |
| GET | `/api/drafts` | list drafts, newest first | 200 `[…]` |
| GET | `/api/drafts/{id}` | read draft | 200 draft |
| PATCH | `/api/drafts/{id}` | edit intake fields (intake only) | 200 draft, 409 otherwise |
| POST | `/api/drafts/{id}/draft` | generate JD with the LLM | 201 version, 502 on bad model output |
| POST | `/api/drafts/{id}/level` | level against a family rubric | 201 version, 409 without a draft, 422 unknown family/level |
| GET | `/api/drafts/{id}/versions` | version history, newest first | 200 `[…]` |
| GET | `/api/drafts/{id}/export?format=json\|markdown` | download | 200 file, 409 without a version |
| POST | `/api/drafts/{id}/post` | publish via the ATS adapter | 201 posting, 502 on ATS failure |
| GET | `/api/drafts/{id}/postings` | posting attempts | 200 `[…]` |

Status flow: `intake → drafted → leveled → posted`. `PATCH` is rejected after `intake`;
regeneration is rejected after `posted`.

Version `content` shape (draft): `summary`, `responsibilities[]`, `requirements[]`,
`nice_to_haves[]`. Leveled versions add `level`, `level_rationale`, `gaps[]`, `changes[]`.