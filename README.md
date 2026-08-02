# Namma Biz

Offline-first AI business advisor for Indian MSMEs. The dashboard includes sales intelligence, predictive low-stock signals, credit attention, a business health score and a contextual AI-advisor experience.

## What is implemented

- React Router pages for dashboard, sales, inventory, customers, AI advisor, reports, notifications, settings, and profile.
- React Query and Axios API integration with visible loading and request error states.
- Product CRUD, inventory-aware manual sales, customer credit/payment recording, moving-average forecasts, low-stock notifications, reports, and data-grounded advisor responses.
- SQLite persistence through SQLAlchemy with models for all specified business tables.
- Natural-language credit/payment processing in English and mixed-language input; unrecognised entries receive a data-backed advisor response.
- Global React error boundary and FastAPI CORS/lifecycle configuration.

## Run the frontend

```bash
npm install
npm run dev
```

## Run the API

```bash
cd backend
python -m venv .venv
.venv\\Scripts\\activate
pip install -r requirements.txt
uvicorn main:app --reload --port 8000
```

## Architecture next steps

- Use IndexedDB as the client-side source of truth and queue mutations with UUIDs.
- Add an authenticated `/sync` endpoint that resolves conflicts by version/timestamp and returns rejected mutations.
- Store inventory, sales, customers, credits and audit logs with SQLAlchemy; run SQLite locally and PostgreSQL in cloud deployments.
- Pass aggregated, permission-scoped business facts to the AI layer—never let model responses mutate data without validated tool calls.
- Add an application service worker before production deployment.

Copy `.env.example` to `.env`; keep `OPENAI_API_KEY` server-side only.

## Verification

`npm run build` completes successfully. Python modules also pass `py_compile`.

## Change log

- Added `src/App.tsx`, `src/services/api.ts`, and `src/components/ErrorBoundary.tsx`.
- Updated `src/main.tsx`, `package.json`, and the existing dashboard integration.
- Added `backend/database.py`, `backend/models.py`, `backend/schemas.py`, and `backend/services.py`.
- Replaced the initial non-persistent FastAPI stub with a SQLite-backed API.
