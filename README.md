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
