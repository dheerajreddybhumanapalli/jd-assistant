# JD Assistant

Draft, level and publish job descriptions.

- `backend/` — FastAPI + SQLModel API (Python 3.12, managed with uv)
- `frontend/` — React + TypeScript SPA (Vite)

## Local run

```bash
cd backend && cp .env.example .env && uv sync && uv run uvicorn app.main:app --reload --port 8000
cd frontend && npm install && npm run dev
```

API docs: http://localhost:8000/docs · App: http://localhost:5173

See `docs/sdlc.md` for the issue → branch → PR workflow.