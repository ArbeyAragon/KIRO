# Implementation Plan: Guardian Circle MVP

Scope: 36-hour hackathon MVP. MOCK_MODE is the default locally; real Bedrock Nova in the cloud with MOCK fallback.

## Conventions

- Everything is written in English (code, comments, docs, commits). Only the UI has an EN/ES switch.
- Tasks 1 to 3 give a running app end to end (backend, database, frontend talking to the API). From task 4 on, each task adds one demoable slice.
- Every UI task adds its strings to both `en.json` and `es.json`, so the i18n parity test (task 14) never has a backlog.
- After each task: run the whole test suite, start both services in MOCK_MODE, check the slice in the browser, and make one small commit.
- Never create AWS resources, deploy, or call real Bedrock without the user's explicit confirmation. Deployment is outside this spec (see "After the MVP").

## Tasks

- [x] 1. Backend skeleton with MOCK_MODE and health endpoint
  - Create `backend/` with `pyproject.toml` (Python 3.12+), FastAPI app, `config.py` using pydantic-settings, and the env variables from design section 4.2 (`MOCK_MODE` defaults to true).
  - Add a stub `AIAdapter` that returns mock data and exposes the current mode and last source.
  - Implement `GET /health` returning `{ status, mode, last_source }`.
  - Add CORS for the configured origins and the standard error shape `{ error: { code, message } }`.
  - Add `.env.example` (no secrets).
  - **Tests:** pytest for `/health`; settings defaults (`MOCK_MODE` true, model IDs); `MOCK_MODE=false` is reported as `mode: "real"`; error shape for an unknown route.
  - _Requirements: 6.1, 6.3, 6.6, 6.7_

- [x] 2. Repository, SQLite and demo data
  - Define the `Repository` protocol and the SQLite implementation with the tables `seniors`, `alerts`, `moods`, `scans` (design 4.7), created on startup.
  - Implement the deterministic `seed_demo()` and `reset_demo()` (design 4.8): one demo Senior, 7 days of moods, about 5 alerts of different types and statuses, using `is_seed`.
  - Run the seed on startup. Add `GET /api/senior`, `GET /api/alerts`, `GET /api/moods` and `POST /api/demo/reset`.
  - **Tests:** pytest for seed on empty database; seed idempotency; reset removes user-created rows and restores seed rows; endpoints return newest first. Hypothesis: seeding twice, in any number of repetitions, always gives the same data (deterministic and not duplicated).
  - _Requirements: 4.1, 4.3, 8.1, 8.2, 8.3, 8.6_

- [x] 3. Frontend skeleton running end to end
  - Create `frontend/` with Vite, React 18, TypeScript (strict), Vitest, Testing Library and `react-i18next` (EN and ES files with the first keys).
  - Add the router and layout, bottom navigation with four large labelled buttons (Home, Scam Shield, Scan, Dashboard), the `api.ts` client with a Vite dev proxy to the backend, and the design tokens (20px base font, 64px targets, standard and high-contrast themes).
  - Add `ModeIndicator` (reads `/health`), `DemoBanner` (reads `/api/senior`) and a Senior Home shell that shows the Senior name from the API.
  - Add a root `scripts/dev.sh` (or `Makefile`) that starts backend and frontend in MOCK_MODE, and a short "Run locally" section in a temporary README.
  - **Tests:** Vitest for App render, navigation links, `ModeIndicator` showing mock mode from a mocked `/health`, `DemoBanner` visible, and the base font size and button size tokens.
  - **Demo:** both services start with one command and the browser shows the Senior Home with the "Demo" label and "Mock AI" indicator.
  - _Requirements: 1.1, 6.6, 8.5_

- [ ] 4. SOS button and caregiver alert
  - Backend: `POST /api/sos` creates an `sos` Alert.
  - Frontend: `SosButton` fixed and visible on every Senior screen with a text label; `SosConfirmDialog` with "Yes, send help" and "Cancel", initial focus on Cancel; `aria-live` confirmation; emergency-services notice; calm message and reminder to call local emergency services when the server is unreachable.
  - Add the shared `EthicsNotice` component.
  - **Tests:** pytest for `POST /api/sos` (creates exactly one alert, newest first in the list); Vitest for confirm sends one request, cancel sends none, focus starts on Cancel, notice shown, button visible on all routes.
  - _Requirements: 1.2, 1.3, 1.4, 1.5, 1.6, 7.1, 7.5_

- [ ] 5. Daily mood check-in
  - Backend: `POST /api/mood` stores the mood and returns an acknowledgement via the Senior agent path of the adapter (mock messages in EN and ES, no medical advice); mood 1 creates a `low_mood` Alert. Add the `source` field.
  - Frontend: `MoodCheckin` with five labelled options (text plus icon), kind acknowledgement in a live region.
  - **Tests:** pytest for storing a mood, validation of values outside 1 to 5 (422), `low_mood` alert only for 1; Hypothesis: for every value in 1 to 5 the response has a non-empty message and an alert exists if and only if the value is 1. Vitest for options, submit and acknowledgement.
  - _Requirements: 1.7, 1.8, 1.9, 6.2_

- [ ] 6. Speech hooks and Read aloud on Senior Home
  - Implement `useSpeechSynthesis` and `ReadAloudButton` (hidden when unsupported, second press stops, language mapping EN to `en-US` and ES to `es-ES`). Add it to Senior Home to read the main screen text.
  - Implement `useSpeechRecognition` (used later by Scam Shield) with the same support detection.
  - **Tests:** Vitest with a mocked `speechSynthesis`: speaks the expected text and language, stops on the second press, button not rendered when unsupported; recognition hook reports `supported: false` when the API is absent and exposes errors on permission denial.
  - _Requirements: 1.10, 1.11, 1.12, 2.9, 2.10, 2.11, 7.7, 7.8, 7.9_

- [ ] 7. Care Dashboard
  - Backend: `PATCH /api/alerts/{id}/ack` (404 for unknown IDs).
  - Frontend: `Dashboard` page with `AlertFeed` (type, timestamp, status, "Acknowledge" button), `MoodList` (date and label), and friendly empty states; refresh button and refresh on mount.
  - **Tests:** pytest for acknowledge (status changes, 404, idempotent); Vitest for feed order, acknowledging updates the row, empty state. Manual demo: press SOS, open the dashboard, see the new alert at the top.
  - _Requirements: 4.1, 4.2, 4.3, 4.4, 4.5_

- [ ] 8. Scam Shield backend
  - Add the Scam agent path in the adapter: deterministic keyword-rule mock (urgent payment words, gift cards, links, requests for codes or passwords, "grandchild in trouble"), Pydantic `ScamResult` validation.
  - Implement `POST /api/scam/check` (422 for empty or over 5,000 characters, no AI call) and `POST /api/scam/notify` (creates a `scam_high` Alert, excerpt cut to 200 characters).
  - Mock results exist in EN and ES.
  - **Tests:** pytest for validation errors, notify, mock results for known samples (obvious scam gives high, harmless message gives low). Hypothesis: for any input text the risk is always low, medium or high, and a non-low result always has at least one red flag and an action.
  - _Requirements: 2.1, 2.2, 2.3, 2.4, 2.5, 2.6, 6.2_

- [ ] 9. Scam Shield UI
  - Frontend: `ScamShield` page with a large text area, character counter, submit button, `RiskBadge` (text plus shape, not color alone), red flags list, recommended action, "Notify my caregiver" button for high risk, `ReadAloudButton` for the result, `DictationButton` filling the text area (hidden when unsupported), and the `EthicsNotice`.
  - **Tests:** Vitest for submit and result rendering, empty and too-long errors, notify button only for high risk, dictation button hidden when unsupported and fills the text when supported (mocked), read-aloud content includes risk, flags and action.
  - **Demo:** paste a fake SMS, get a high-risk result, hear it read aloud, notify the caregiver, and see the alert in the dashboard.
  - _Requirements: 2.1, 2.3, 2.6, 2.7, 2.8, 2.9, 2.10, 2.11, 7.1, 7.6_

- [ ] 10. Safety score and sample room data
  - Implement `services/scoring.py` with the weights from design 4.6.
  - Add the placeholder images `room_cluttered.jpg` and `room_safe.jpg` in `backend/app/mock/samples/` (generated, flagged in the README until the user replaces them with real photos), the static route for them, and `GET /api/scan/samples`.
  - Implement `mock/scan_samples.py` with the pinned hazard lists from design 4.3.1 (cluttered: 5 hazards, score 49; safe: 1 hazard, score 98; other uploads: hash modulo 3).
  - **Tests:** pytest for exact score values of the two samples and the pinned hazards per sample; Hypothesis: score is always an integer from 0 to 100, no hazards gives 100, adding a hazard never raises the score, raising a severity never raises the score.
  - _Requirements: 3.4, 3.8_

- [ ] 11. SafeHome Scan API
  - Implement `POST /api/scan` (multipart file or `sample_id`, `lang`): size limit 5 MB (413), JPEG or PNG only checked by magic bytes (415), UUID file names stored outside the web root, `scans` row saved, `unsafe_home` Alert when the score is below 50.
  - Add the Scan agent path in the adapter with Pydantic `ScanResult` validation (types and zones from fixed enums, severity 1 to 5).
  - **Tests:** pytest for valid upload, wrong type, spoofed extension, oversize, sample ID, alert created below 50 and not at or above 50; Hypothesis: any hazard list from the mock produces valid enum values and a score in range.
  - _Requirements: 3.1, 3.2, 3.3, 3.4, 3.9, 6.2_

- [ ] 12. SafeHome Scan UI and 3D room twin
  - Frontend: `SafeHomeScan` page with photo upload, "Use sample photo" picker, `ScoreGauge` (with `formatScore`), `HazardList` (text alternative), `RoomTwin` in react-three-fiber with the zone mapping from `hazardZones.ts`, markers with number and shape plus color, reduced-motion handling, `ReadAloudButton`, and the `EthicsNotice`.
  - **Tests:** Vitest for upload validation messages, hazard list rendering, one marker per hazard with number labels, canvas `aria-label`, read-aloud text. fast-check: `formatScore` returns a clean string for any integer input and never throws. Unit test: every zone in the enum has coordinates.
  - **Demo:** pick the cluttered sample, see five markers in the 3D room, score 49, and an `unsafe_home` alert in the dashboard.
  - _Requirements: 3.3, 3.5, 3.6, 3.7, 3.8, 3.10, 7.1, 7.6_

- [ ] 13. Real Bedrock path with fallback chain
  - Implement the Strands agents (Senior, Scam, Scan) with `BedrockModel` from settings (`boto_client_config` timeout and retries), the JSON-only prompts with language and safety rules, and the `Orchestrator` router.
  - Implement the adapter chain: primary model, then `BEDROCK_FALLBACK_MODEL_ID` on access or model-unavailable errors, then mock with `source="fallback"`. Report `model_used` in `/health`.
  - **Tests:** pytest with fake agents (no network, no AWS calls): valid JSON gives `source="real"`; invalid JSON, schema violations and exceptions give `source="fallback"`; an access error on the primary model switches to the fallback model once; `MOCK_MODE=true` never constructs a Bedrock client. UI test: the `ModeIndicator` shows the fallback notice.
  - **Manual check (needs user confirmation first):** read-only `aws sts get-caller-identity` and a model access check before any real call. A single real call costs money, so ask first.
  - _Requirements: 6.2, 6.4, 6.5, 6.6, 6.7_

- [ ] 14. Language switch EN/ES
  - Frontend: `LanguageSwitch` on every screen, persistence in `localStorage`, browser language detection, fallback to English, `lang` sent to the backend, layout checked in Spanish.
  - Backend: verify that every mock response exists in both languages.
  - Wire up the manual "i18n sync" hook: it uses the key parity test to find and fill missing keys.
  - **Tests:** Vitest for parity between `en.json` and `es.json` (same keys), switching without reload, persistence, English fallback for a missing key; pytest that every mock result has EN and ES text.
  - _Requirements: 5.1, 5.2, 5.3, 5.4, 5.5_

- [ ] 15. Accessibility, safety and hardening pass
  - Apply the high-contrast theme toggle everywhere, visible focus rings, landmarks, one `h1` per page, `prefers-reduced-motion`.
  - Add the in-memory rate limiter (30 requests per minute per IP on POST routes) and make sure logs never contain full user text.
  - Review every screen against `.kiro/steering/accessibility.md`.
  - **Tests:** `jest-axe` on all four pages in both languages; size tests for base font 20px and 64px targets; keyboard test for the SOS flow; pytest for the rate limiter (429 after the limit) and for logging (no full text).
  - _Requirements: 7.1, 7.3, 7.4, 7.5, 7.6, 6.7_

- [ ] 16. Documentation, license and custom agent
  - Write `README.md` (what it is, run locally in MOCK_MODE in under 5 minutes, real Bedrock instructions, sample photo note, privacy note about browser speech, test credentials: none needed), `docs/api.md`, `docs/kiro-usage.md` (honest account of steering, spec, hooks, MCP, property tests and the custom agent, with links into `.kiro/`) and an MIT `LICENSE`.
  - Add `.kiro/agents/care-reviewer.json`, an agent that reviews changes against `accessibility.md` and `product.md` (kind tone, no medical advice).
  - Confirm `.kiro` is not in `.gitignore`.
  - Run the full test suite and a manual smoke test in MOCK_MODE on a fresh clone.
  - **Tests:** none new; the full suite must pass.
  - _Requirements: all_

## After the MVP (outside this spec, needs separate approval)

- Create the public GitHub repository and push (after user confirmation).
- Write `AWS_DEPLOY.md` and deploy: Amplify or S3 for the frontend, App Runner or Lambda for the backend, real Bedrock Nova 2 Lite with Nova Lite fallback and MOCK fallback. Every step that creates resources or costs money needs explicit confirmation first.
- Stretch goals: Meds & Routine, Nova Sonic voice, DynamoDB, Cognito.
- Submission: demo video under 3 minutes, Devpost form, LinkedIn post with #KiroweenHackathon26.
