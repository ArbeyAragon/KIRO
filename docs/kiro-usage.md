# How Guardian Circle Used Kiro

Guardian Circle was developed in Kiro through steering, an approved requirements/design/tasks spec, Agent Hooks, the AWS Documentation MCP, property-based tests, a custom reviewer, and small task commits. This document distinguishes repository evidence from session-only observations and does not claim use that cannot be verified.

## Steering before implementation

The first project commit, [`1961eec`](https://github.com/ArbeyAragon/KIRO/commit/1961eec), added four steering files before application code.

| Steering file | Rule | Verifiable effect in code |
|---|---|---|
| [product.md](../.kiro/steering/product.md) | Human-confirmed, closed-loop protection; honest AI; no medical/emergency replacement | [`actions.py`](../backend/app/services/actions.py) enforces explicit human creation and the Action state machine. [`SourceBadge.tsx`](../frontend/src/components/SourceBadge.tsx) renders honest provenance. Scam/scan analysis does not automatically create Actions. |
| [accessibility.md](../.kiro/steering/accessibility.md) | WCAG 2.1 AA target, 20px Senior text, 64px controls, high contrast, keyboard and reduced motion | [`tokens.css`](../frontend/src/styles/tokens.css) defines `1.25rem` base text, `4rem` touch targets, focus outlines, high-contrast tokens, and reduced-motion rules. [`SosButton.tsx`](../frontend/src/components/SosButton.tsx) starts focus on Cancel and announces delivery/failure states. |
| [tech.md](../.kiro/steering/tech.md) | React/FastAPI/SQLite, deterministic MOCK_MODE, Nova model configuration | [`config.py`](../backend/app/config.py) defaults MOCK_MODE and model IDs. The repository interface and SQLite implementation live under [`backend/app/repo`](../backend/app/repo). The React/Vite frontend is under [`frontend`](../frontend). |
| [structure.md](../.kiro/steering/structure.md) | English monorepo with `.kiro`, `frontend`, `backend`, `infra`, and `docs` | Source and tests follow the declared backend/frontend split. This Task 16 commit completes the `docs/` target. `.kiro` remains tracked. |

The later [`4a70a01`](https://github.com/ArbeyAragon/KIRO/commit/4a70a01) revision expanded [product.md](../.kiro/steering/product.md) with the final positioning and closed-loop principles.

## Spec workflow and approvals

The spec lives at [`.kiro/specs/guardian-circle-mvp`](../.kiro/specs/guardian-circle-mvp):

1. [requirements.md](../.kiro/specs/guardian-circle-mvp/requirements.md) was drafted with EARS acceptance criteria, reviewed, and approved.
2. [design.md](../.kiro/specs/guardian-circle-mvp/design.md) followed with architecture, schemas, APIs, model facts, state transitions, and test properties.
3. [tasks.md](../.kiro/specs/guardian-circle-mvp/tasks.md) converted the design into small testable commits.

Verifiable chronology:

- [`e2c27a0`](https://github.com/ArbeyAragon/KIRO/commit/e2c27a0): AWS Documentation MCP configuration and first requirements draft.
- [`21db6e3`](https://github.com/ArbeyAragon/KIRO/commit/21db6e3): approved requirements additions for browser speech and deterministic demo data.
- [`1ebcd15`](https://github.com/ArbeyAragon/KIRO/commit/1ebcd15): first design draft.
- [`3192a46`](https://github.com/ArbeyAragon/KIRO/commit/3192a46): approved Nova 2 Lite primary/Nova Lite fallback design and sample-photo mocks.
- [`5c59a8e`](https://github.com/ArbeyAragon/KIRO/commit/5c59a8e): first task plan.
- [`4a70a01`](https://github.com/ArbeyAragon/KIRO/commit/4a70a01): external acid-test revision.

The external acid-test review drove these concrete changes in `4a70a01`:

- closed-loop Actions and immutable history;
- explicit human confirmation/dismissal;
- normalized SafeHome bounding boxes in 0–1000 coordinates;
- numbered markers on the photo and **Approximate room layout** wording;
- Open observations index instead of a Safety Score;
- exact `Demo result`, `Live AI`, and fallback Source semantics;
- Scam prompt-injection boundary and deterministic risk floor;
- same-Room re-scan verification; and
- the planned evaluation script and metrics.

Tasks 1–3 remained complete; Tasks 4 onward were reprioritized into P0/P1/P2.

## Agent Hooks

The repository contains two Kiro v2 PostFileSave hooks added in [`583dd39`](https://github.com/ArbeyAragon/KIRO/commit/583dd39):

| Hook | Trigger and matcher | Intended response |
|---|---|---|
| [pytest-backend-on-save.json](../.kiro/hooks/pytest-backend-on-save.json) | `PostFileSave`, `(^|/)backend/.*\.py$` | Run relevant pytest tests, fix failures caused by the Python change, and do not complete while failing. |
| [accessibility-frontend-on-save.json](../.kiro/hooks/accessibility-frontend-on-save.json) | `PostFileSave`, `(^|/)frontend/src/.*\.tsx$` | Review saved TSX against accessibility steering, fix introduced violations, and run relevant frontend tests. |

### Evidence boundary for hook failures

The repository has no committed hook execution log, transcript, or CI artifact. Git history cannot prove whether a failure was discovered by a PostFileSave hook, a manual test run, or another Kiro turn. Therefore this document does **not** invent two “hook-caught” failures.

The Kiro-driven test/review loop did produce verifiable regression fixes, including:

- Vite generated-config/build cleanup in [`329f155`](https://github.com/ArbeyAragon/KIRO/commit/329f155), with source-only TypeScript build configuration.
- Legacy SQLite migration protection in [`2f9afd7`](https://github.com/ArbeyAragon/KIRO/commit/2f9afd7), with a regression test that constructs the old schema and verifies preservation.
- SPA deep-link and cold-start routing in [`bfa6ab0`](https://github.com/ArbeyAragon/KIRO/commit/bfa6ab0), with server-level route tests.
- Starlette/FastAPI 404 envelope coverage in [`245f8db`](https://github.com/ArbeyAragon/KIRO/commit/245f8db), through `test_unknown_route_uses_standard_error_shape`.

This distinction is deliberate: the hook configuration is auditable, but attribution of a particular failure to a hook is not.

## Manual i18n workflow

Current Kiro hooks do not support creating a new user-clicked/manual hook in the v2 hook schema. The supported replacement is [`.kiro/steering/i18n-sync.md`](../.kiro/steering/i18n-sync.md), a steering file with `inclusion: manual`, invoked in a newly loaded Kiro session as `/i18n-sync` or `#i18n-sync`.

It instructs Kiro to compare English and Spanish resources, add matching keys, preserve code/docs in English, mark uncertain translations, and run relevant tests. It is guidance, not an executable script. Task 17’s persisted language switch and formal key-parity test remain pending.

## AWS Documentation MCP

[`.kiro/settings/mcp.json`](../.kiro/settings/mcp.json) configures `awslabs.aws-documentation-mcp-server@latest` through `uvx`.

The [design](../.kiro/specs/guardian-circle-mvp/design.md) records these model IDs as verified through the AWS Documentation MCP:

| Model | ID |
|---|---|
| Nova 2 Lite direct | `amazon.nova-2-lite-v1:0` |
| Nova 2 Lite US inference profile (planned default) | `us.amazon.nova-2-lite-v1:0` |
| Nova 2 Lite global alternative | `global.amazon.nova-2-lite-v1:0` |
| Nova Lite direct | `amazon.nova-lite-v1:0` |
| Nova Lite US inference profile (planned fallback) | `us.amazon.nova-lite-v1:0` |

The design also records that these models do not support Bedrock structured outputs, so responses must be parsed and validated with Pydantic. Task 13 remains pending: the repository currently contains no Strands/AWS SDK dependency, no live provider, and no real Bedrock call.

## Property-based testing

### Hypothesis (backend)

| Property | File |
|---|---|
| Repeated deterministic seed calls never duplicate the seeded dashboard/Action data | [`test_repository.py`](../backend/tests/test_repository.py) |
| Only allowed Action status edges succeed; invalid edges preserve state/history | [`test_actions.py`](../backend/tests/test_actions.py) |
| Arbitrary prompt-injection text preserves Scam response schema and creates no Action | [`test_scam.py`](../backend/tests/test_scam.py) |
| Open observations index stays 0–100 and cannot increase when Observations are resolved | [`test_observations.py`](../backend/tests/test_observations.py) |
| Valid bounding boxes remain within 0–1000 with positive area | [`test_observations.py`](../backend/tests/test_observations.py) |
| Bounding-box IoU is symmetric, bounded, and equals one for identical boxes | [`test_matching.py`](../backend/tests/test_matching.py) |

### fast-check (frontend)

| Property | File |
|---|---|
| Action Board exposes only valid next transitions for every status/kind | [`actions.test.ts`](../frontend/src/lib/actions.test.ts) |
| Arbitrary bounding boxes map inside the normalized overlay | [`observations.test.ts`](../frontend/src/lib/observations.test.ts) |
| Any integer formats as an index from 0–100 | [`observations.test.ts`](../frontend/src/lib/observations.test.ts) |

Example-based tests additionally cover SOS delivery, Source labels, upload validation, explicit Action creation, same-Room verification, and fallback verification prohibition.

## Named bugs and regression fixes

### Generated Vite config artifacts — `329f155`

Task 3 originally used a composite TypeScript build that emitted `vite.config.js` and `vite.config.d.ts` next to the canonical TypeScript file. [`329f155`](https://github.com/ArbeyAragon/KIRO/commit/329f155) changed the build to `tsc -p tsconfig.app.json && vite build` and removed generated config artifacts.

### Existing database migration — `2f9afd7`

An existing Task 4 SQLite database did not have the new Action/idempotency schema. [`2f9afd7`](https://github.com/ArbeyAragon/KIRO/commit/2f9afd7) added an additive migration and `test_initialize_safely_migrates_existing_task_4_database` so old Alerts and moods survive the upgrade.

### SPA direct routes and cold start — `bfa6ab0`

A plain FastAPI static mount would either shadow backend routes or fail BrowserRouter deep links. [`bfa6ab0`](https://github.com/ArbeyAragon/KIRO/commit/bfa6ab0) added guarded SPA fallback routing and tests for `/`, `/scam`, `/scan`, `/dashboard`, `/health`, OpenAPI/docs, missing APIs, missing assets, and repeated cold start.

### Standard API 404 shape — `245f8db`

[`245f8db`](https://github.com/ArbeyAragon/KIRO/commit/245f8db) registered the Starlette HTTP exception handler and added a regression test for `{"error":{"code":"not_found","message":"Not Found"}}`.

## Task-to-commit evidence

| Task | Commit | Tests introduced or expanded |
|---|---|---|
| 1 — Backend/health | [`245f8db`](https://github.com/ArbeyAragon/KIRO/commit/245f8db) | Settings defaults/CORS, mock/real health, standard 404 envelope. |
| 2 — SQLite/demo seed | [`9767e98`](https://github.com/ArbeyAragon/KIRO/commit/9767e98) | Seed content/order, deterministic idempotent seed, reset, populated API. |
| 3 — Frontend shell | [`25bcfca`](https://github.com/ArbeyAragon/KIRO/commit/25bcfca) | Connected Senior Home, navigation, Demo/Mock indicators, 20px/64px tokens. |
| 4 — Honest SOS | [`233d59d`](https://github.com/ArbeyAragon/KIRO/commit/233d59d) | SOS persistence/retry, key validation, Cancel-first focus, offline/failure copy, persistent button. |
| 5 — Action domain | [`2f9afd7`](https://github.com/ArbeyAragon/KIRO/commit/2f9afd7) | State-machine property, history, idempotency, actors/evidence, migration, duplicate headers. |
| 6 — Scam API | [`7b35d7c`](https://github.com/ArbeyAragon/KIRO/commit/7b35d7c) | Rules/risk floor, prompt boundary, invalid-output fallback, injection property, explicit Action eligibility. |
| 7 — Scam UI | [`fbebd74`](https://github.com/ArbeyAragon/KIRO/commit/fbebd74) | Source label, bounded low copy, explicit family Action, retry key, validation. |
| 8 — Observation domain | [`2cbf33e`](https://github.com/ArbeyAragon/KIRO/commit/2cbf33e) | Index and bbox properties, invalid-box rejection, pinned samples. |
| 9 — SafeHome API | [`7b000fb`](https://github.com/ArbeyAragon/KIRO/commit/7b000fb) | Rooms/scans seed, upload security, persistence, fallback bbox, explicit Observation Action. |
| 10 — SafeHome UI | [`b713d20`](https://github.com/ArbeyAragon/KIRO/commit/b713d20) | Shared marker numbers, progress words/index, explicit create/dismiss, bbox/index fast-check. |
| 11 — Action Board | [`1256394`](https://github.com/ArbeyAragon/KIRO/commit/1256394) | Board grouping, transition property, history, confirmation dialogs, Alerts. |
| 12 — Re-scan verification | [`9712d6d`](https://github.com/ArbeyAragon/KIRO/commit/9712d6d) | IoU property, absent/present/fallback verification, idempotent failed evidence. |

The separate deployment commit [`bfa6ab0`](https://github.com/ArbeyAragon/KIRO/commit/bfa6ab0) added Docker/Render and cold-start tests.

## Custom care reviewer

The current Kiro custom-agent format is Markdown frontmatter. [`.kiro/agents/care-reviewer.md`](../.kiro/agents/care-reviewer.md) is read-only (`tools: ["read"]`) and checks:

- product and accessibility steering;
- calm, non-medical copy;
- exact Source labels and fallback warning;
- 20px/64px Senior rules;
- keyboard/screen-reader behavior; and
- human-controlled closed-loop Actions.

Invocation in a newly loaded Kiro workspace session:

```text
/care-reviewer Review the current frontend changes against product.md and accessibility.md.
```

### Review run recorded during Task 16

The active session’s agent registry predated the newly created file, so direct sub-agent invocation returned `Agent 'care-reviewer' not found`. `kiro-cli` was also unavailable on this machine. To execute the review without inventing a result, a fresh read-only agent was given the exact `care-reviewer.md` instructions and the current frontend files.

It reported:

- **Blocker:** persisted SOS was described as delivery; this conflicts with the implemented product contract unless “Care Circle” remains explicitly defined as this dashboard. README now states that boundary, but no external delivery exists.
- **High:** SafeHome can retain stale room context during room changes; fallback verification outcomes should be guarded again in the UI; Observation dismissal is local-only; Scam async results need stronger screen-reader announcement; dashboard dialogs need focus management.
- **Medium:** dashboard observation content lacks the shared informational notice; bottom-navigation spacing/text minimums need review; high-risk Scam results present competing primary actions.
- **Low:** raw enum labels and hard-coded Action titles need EN/ES polish.

The review changed no product code. These findings belong to pending Task 15.2/P2 work and are listed in the README limitations where relevant. Backend tests already enforce that fallback scans cannot change a resolved Action to verified.

## Honest remaining gaps

- Task 13: real Strands/Bedrock provider and one approved real call.
- Task 14: mood submission, read-aloud/dictation, full before/after comparison.
- Task 15: evaluation script, accessibility hardening, rate limit/privacy logging.
- Task 17: visible persisted EN/ES language switch and formal parity test.
- Task 18: Scam screenshot input.
- Render configuration is committed, but this document does not claim a live Render URL until one is supplied.
