# WattWise AI

**Energy intelligence for small and medium-sized businesses in North Macedonia.** Built for AJ HACK / VEZILKA Hackathon 2026.

WattWise turns hourly electricity consumption into understandable analytics, anomaly signals, baseline forecasts and transparent energy-cost scenarios. Deterministic backend services calculate every number; the optional VEZILKA LLM explains those results and must not invent measurements or savings.

## Features

- CSV consumption upload, validation, UTC normalization, duplicate removal and explicit synthetic/real label.
- PostgreSQL persistence for datasets, hourly consumption, imported market prices and audit events (SQLite is supported for local development).
- Energy KPIs, daily totals and hourly consumption patterns.
- Explainable anomaly signals (Isolation Forest with statistical fallback); an anomaly is a prompt for human review, not proof of equipment failure.
- Historical weekday/hour baseline forecast. Forecast quality must be measured on a held-out period before production use.
- Import and match hourly FINKI day-ahead prices in EUR/MWh; deterministic cost calculation in EUR.
- What-if cost simulation with visible assumptions.
- Optional qwen4-7 assistant through the VEZILKA OpenAI-compatible LiteLLM proxy.
- Audit log for dataset uploads, price imports, simulations and assistant requests.
- GitHub Actions CI for backend tests and frontend production build.

## Security — do this before use

The credentials shared in the chat should be considered exposed. Ask the organisers to rotate both the LiteLLM and RepoRun keys. Do not copy the old values into this repository. Put newly issued credentials only in GitHub Actions/RepoRun secrets or a local ignored `.env` file. Never put API keys in `VITE_*` variables, frontend code, commits, screenshots or logs.

The `.gitignore` excludes `.env`, databases, Python caches, virtual environments, `node_modules` and build output. The app does not need the LiteLLM key to run its deterministic analytics.

## Run with Docker Compose

1. Clone/download this repository.
2. Create `backend/.env` from `backend/.env.example`.
3. Set a strong local `POSTGRES_PASSWORD` in the root environment or edit the Compose default before sharing/deploying. Set `LITELLM_API_KEY` to the newly rotated team key in `backend/.env` (or leave it blank for template assistant responses).
4. Run from the repository root:

   ```bash
   docker compose up --build
   ```

5. Open the frontend at `http://localhost:5173` and API docs at `http://localhost:8000/docs`.

For a real deployment, use managed secrets and a strong database password. Do not expose the database publicly. RepoRun is team-only (`access: team`) according to the event instructions; configure it in the RepoRun workspace UI using the current organiser instructions. No undocumented RepoRun API is assumed here.

## Run without Docker

Backend (Python 3.11+):

```bash
cd backend
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

Frontend (Node.js 22+):

```bash
cd frontend
npm install
npm run dev
```

For local SQLite, set `DATABASE_URL=sqlite:///./wattwise.db` in the backend environment. Run `alembic upgrade head` from the `backend` directory before starting the API. The API also creates missing tables on startup as a development convenience. PostgreSQL is used by the Docker Compose stack.

## Consumption CSV

Required columns:

```csv
timestamp,consumption_kwh
2026-01-01T00:00:00,12.5
2026-01-01T01:00:00,11.8
```

Values must be numeric and non-negative. Invalid rows and duplicate timestamps are rejected/deduplicated. Timestamps are stored as UTC. The `data_type` field is uploader-declared; the application cannot independently verify that a file is genuinely measured or synthetic. Do not label generated demo data as real meter readings.

## FINKI Energy Time Series price import

Source repository: <https://github.com/eftim-magix/finki-time-series-datasets>

The repository documents processed day-ahead prices at:

`datasets/energy-prices/processed/day_ahead_prices_hourly.csv`

The timestamp key is `timestamp_utc`; the README documents `price_HU_eur_per_mwh` as one available price column. The importer accepts `timestamp_utc` and common price column variants, including `price_MEMO_eur_per_mwh`, `price_HU_eur_per_mwh`, `price_eur_mwh` and `price`. It normalizes timestamps to UTC and price units remain EUR/MWh.

1. Clone the dataset repository separately (do not copy large raw files into this project):

   ```bash
   git clone https://github.com/eftim-magix/finki-time-series-datasets.git
   ```

2. In WattWise, use **Import FINKI day-ahead prices**, select the processed CSV and choose the matching market. The backend accepts `multipart/form-data` at `POST /api/prices/upload` with fields `file`, `market` and `source`.
3. Consumption cost is calculated only for hours where a price timestamp matches. The UI reports matched hours and explicitly labels the result as market-price energy cost, not the final business bill.

Check the dataset repository's current README and individual dataset documentation for attribution and license conditions before redistribution. The dataset repository states that processed tables use `timestamp_utc` in UTC and describes distinct energy-price and MEPSO balancing datasets. Do not treat balancing prices as day-ahead retail tariffs.

## API

- `GET /api/health`
- `POST /api/datasets/upload` — multipart `file`, `data_type=synthetic|real`, optional `source`
- `GET /api/datasets`
- `POST /api/prices/upload` — multipart `file`, `market`, optional `source`
- `GET /api/prices?market=MEMO`
- `GET /api/analytics`
- `GET /api/anomalies`
- `GET /api/forecast?periods=24`
- `GET /api/costs?market=MEMO`
- `POST /api/simulate`
- `POST /api/agent/ask`
- `GET /api/audit`

## GitHub workflow

The `.github/workflows/ci.yml` workflow runs the backend test suite and frontend TypeScript/Vite production build on pushes and pull requests. Commit the project to your GitHub repository, then check the **Actions** tab. Add rotated secrets to GitHub/RepoRun settings only if a workflow actually needs them; current CI does not call VEZILKA or require credentials.

## Current limitations — be transparent in the demo

- This hackathon MVP has one active consumption dataset per deployment; it is not yet a multi-tenant product with business-level access controls.
- Price imports are uploaded by the operator; no automatic scheduled sync is configured.
- The FINKI source repository has no license specified for the repository as a whole in the project brief. Verify individual dataset terms and attribution before redistribution.
- Market day-ahead price is not a customer's contracted tariff or final invoice. Savings only apply if the customer's tariff varies by time and the operation can be shifted.
- The baseline forecast is not a production-grade model. Evaluate it using a chronological holdout and MAE/MAPE before presenting accuracy claims.
- The anomaly detector produces review signals, not diagnoses or proof of energy loss.
- The AI assistant is optional; calculations and core analytics work without an LLM.
- RepoRun deployment must be completed in the team workspace UI using organiser-provided instructions. This repository intentionally does not invent an undocumented deployment API or expose the app publicly.

## Demo dataset

`sample_data/synthetic_bakery_4weeks.csv` is generated synthetic bakery-like hourly consumption for the demo. Select **Synthetic demo** during upload.
