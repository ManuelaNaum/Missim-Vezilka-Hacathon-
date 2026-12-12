# RepoRun deployment checklist

This project is prepared for deployment in the AJ HACK team workspace. A live RepoRun deployment has not yet been created.

## 1. Upload and extract

Upload the contents of this `wattwise-ai` folder to the repository root (not the enclosing folder). The expected root layout is `backend/`, `frontend/`, `sample_data/`, `.github/`, `docker-compose.yml`, and `README.md`.

## 2. Required runtime configuration

Set these as RepoRun workspace secrets/environment variables. Never commit real credentials:

- `DATABASE_URL`: PostgreSQL connection string, using the driver format expected by the backend (for example `postgresql+psycopg://...`).
- `LITELLM_BASE_URL`: `https://litellm.vezilka.ai/v1`
- `LITELLM_API_KEY`: a newly rotated team key.
- `LITELLM_MODEL`: the model name assigned to this team.
- `CORS_ORIGINS`: exact deployed frontend origin(s), comma-separated if the app supports multiple.
- `VITE_API_URL`: public API base URL, supplied at frontend build time. This is public configuration; do not put secrets in any `VITE_*` variable.

Use a managed PostgreSQL service if RepoRun provides one. Keep the database private and enable persistent storage/backups.

## 3. Services

- API: build from `backend/Dockerfile`; expose container port `8000`.
- Web: build from `frontend/Dockerfile`; expose container port `8080`.
- Database: PostgreSQL 16; private network only, persistent volume.

The API container runs `alembic upgrade head` before starting Uvicorn. Confirm the database is reachable before starting the API.

## 4. Network and workspace constraints

The AJ HACK RepoRun workspace is team-scoped and may not have public internet access. Confirm that it can pull base images and install Python/npm dependencies. The LiteLLM endpoint must also be reachable from the workspace. Do not assume public inbound access; use the workspace's supported preview/ingress mechanism.

## 5. Smoke tests after deployment

- Open the API health endpoint `/health` (or the health route documented by the backend).
- Open the frontend preview URL and confirm it can reach the API.
- Import the included synthetic bakery CSV.
- Verify dashboard KPIs, anomaly/forecast output, and price matching.
- Test the LLM assistant only after the rotated key and model are configured.

A successful GitHub Actions build does not itself deploy the application. Deployment still requires a RepoRun workspace, configured secrets, service URLs, and a successful runtime smoke test.
