# Guardian Circle: Project Structure

Monorepo layout:

```
.
├── .kiro/                 # steering, specs, hooks, agents, MCP settings (never gitignored)
├── frontend/              # React + Vite + TypeScript PWA
│   └── src/
│       ├── components/    # PascalCase .tsx components
│       ├── pages/         # Senior Home, Scam Shield, SafeHome Scan, Dashboard
│       ├── i18n/          # en.json, es.json
│       └── lib/           # api client, score formatter
├── backend/
│   ├── app/
│   │   ├── api/           # FastAPI routers, one file per module
│   │   ├── agents/        # Strands agents and orchestrator
│   │   ├── repo/          # repository interface, SQLite (and DynamoDB) implementations
│   │   ├── mock/          # deterministic MOCK_MODE data
│   │   └── models/        # Pydantic schemas
│   └── tests/             # pytest and Hypothesis
├── infra/                 # AWS CDK or deployment scripts
├── docs/                  # api.md, kiro-usage.md
├── README.md
└── LICENSE
```

## Conventions

- Everything is written in English: code, comments, docs, commit messages.
- Python: snake_case modules and functions, type hints everywhere.
- TypeScript: PascalCase components, camelCase functions, no `any`.
- Tests sit next to their layer: `backend/tests/` and `*.test.ts(x)` beside frontend sources.
- Small commits, one per task, with the test suite passing.
- `.kiro/` must stay tracked in git.
