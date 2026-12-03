# Guardian Circle: Tech Stack

Scope: 36-hour hackathon MVP. MOCK_MODE is the default locally; real Bedrock Nova in the cloud with MOCK fallback.

## Frontend

- React 18, Vite, TypeScript (strict).
- Three.js through react-three-fiber (and drei) for the 3D room twin.
- PWA (manifest and service worker).
- i18n with EN and ES resource files.
- Tests: Vitest and React Testing Library; fast-check for property tests.

## Backend

- Python 3.12+, FastAPI, Pydantic v2.
- Strands Agents SDK: one agent per module (Senior, Scam, Scan) plus an orchestrator.
- Amazon Bedrock with Amazon Nova 2 Lite for vision and reasoning (`BEDROCK_MODEL_ID`, default `us.amazon.nova-2-lite-v1:0`), with Amazon Nova Lite (`BEDROCK_FALLBACK_MODEL_ID`, `us.amazon.nova-lite-v1:0`) as the fallback when Nova 2 Lite is not enabled. Model IDs were verified through the AWS Documentation MCP; see `design.md`.
- Tests: pytest and Hypothesis.

## Data and storage

- Repository interface with a SQLite implementation locally. A DynamoDB implementation is a stretch goal.
- Images on local disk in development and in S3 on AWS.

## MOCK_MODE

- `MOCK_MODE` environment variable. Default is `true` locally.
- When true, every AI call returns deterministic fake data, so the app runs fully offline and tests are reproducible.
- In the cloud the app uses real Bedrock Nova 2 Lite (or Nova Lite as fallback) when credentials allow, and falls back to MOCK_MODE if Bedrock is unavailable.
- AI calls go through one adapter so the mock and real paths share the same response schema.

## Security and cost rules

- No secrets in code or logs. Use environment variables.
- Validate all input at API boundaries (size limits and content types for uploads).
- Never create AWS resources or deploy without explicit user confirmation.
