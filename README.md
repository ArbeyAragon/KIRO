# Guardian Circle

**Independent living, never alone.**

Guardian Circle is an elder-care demo built for Kiroween 2026. The current milestone includes a FastAPI backend, deterministic demo data and a React Senior Home shell. The complete README is delivered in Task 16.

## Run locally in MOCK_MODE

Requirements: Python 3.12+, [uv](https://docs.astral.sh/uv/), Node.js and npm.

```bash
cd backend && uv sync
cd ../frontend && npm install
cd .. && bash scripts/dev.sh
```

Open <http://127.0.0.1:5173>. The API and its OpenAPI page run at <http://127.0.0.1:8000> and <http://127.0.0.1:8000/docs>.

MOCK_MODE is the local default. No AWS credentials are required.

## Tests

```bash
cd backend && uv run pytest
cd ../frontend && npm test
```

## Free Render deployment

The root `Dockerfile` builds the React frontend and serves it from FastAPI in one container. The included `render.yaml` defines one free Docker web service with `/health` as its health check and `MOCK_MODE=true`.

1. In Render, create a Blueprint from this repository.
2. Confirm the `guardian-circle` service uses the Free plan.
3. Deploy without adding a disk or paid service.

Render injects `PORT`; the container defaults to port `10000` elsewhere. Demo data uses SQLite under `/tmp`, so free-instance replacement or redeployment can reset user-created data. A cold start recreates deterministic demo data. Mock and fallback analyses are visibly labelled **Demo result**.

Local container check:

```bash
docker build -t guardian-circle:render .
docker run --rm -p 10000:10000 -e PORT=10000 -e MOCK_MODE=true guardian-circle:render
```

Open <http://localhost:10000>. The API health check is <http://localhost:10000/health>.
