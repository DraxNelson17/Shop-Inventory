# Shop Inventory
A small inventory and order API with tests, CI, logging, health checks and deployment.

## Run locally
    python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
    pip install -r requirements-dev.txt
    pytest
    uvicorn app.main:create_app --factory --reload --env-file .env   # copy .env.example to .env first

API docs: http://localhost:8000/docs

## Configuration
`DATABASE_URL`, `LOG_LEVEL`, `APP_ENV`. Never commit `.env`.

## Deploy (Render)
1. Push to GitHub.
2. In Render, create a Blueprint from the repo (uses `render.yaml`).
3. Copy the service's deploy hook into the GitHub secret `RENDER_DEPLOY_HOOK`.

Pushes to `main` then deploy only after tests and the Docker smoke test pass.

## Health checks
- `/health/live`: the process is up.
- `/health/ready`: the database is reachable (503 if not).

## Known limits
No authentication, so do not use it with real shop data yet. Tables are created at startup; use Alembic once the schema changes. Free hosting tiers have limits; check Render's current terms.
