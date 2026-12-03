# Design Document: Guardian Circle MVP

Scope: 36-hour hackathon MVP. MOCK_MODE is the default locally; real Bedrock Nova in the cloud with MOCK fallback.

## 1. Overview

Guardian Circle is a React PWA backed by a FastAPI service. Every AI feature (Scam Shield, SafeHome Scan, the mood acknowledgement) goes through one AI Adapter that either returns deterministic mock data or calls Amazon Bedrock Nova Lite through a Strands agent. Data lives behind a repository interface (SQLite in the MVP). Speech features run only in the browser.

## 2. Verified model facts

Checked on 2026-12-03.

| Fact | Value | Source |
|---|---|---|
| **Nova 2 Lite model ID (default)** | `amazon.nova-2-lite-v1:0` | AWS Documentation MCP (`read_documentation` on the Nova 2 Lite model card) |
| **Nova 2 Lite US geo profile (default ID used by the app)** | `us.amazon.nova-2-lite-v1:0`, routes within us-east-1, us-east-2, us-west-2 | AWS Documentation MCP |
| Nova 2 Lite other profiles | `eu.`, `jp.`, and `global.amazon.nova-2-lite-v1:0` | AWS Documentation MCP |
| Nova 2 Lite context / max output | 1M tokens / 64K tokens | AWS Documentation MCP |
| Nova 2 Lite structured outputs | **Not supported** | AWS Documentation MCP |
| Nova Lite model ID (documented fallback) | `amazon.nova-lite-v1:0` | AWS Documentation MCP (`read_documentation` on the Nova Lite model card) |
| Geo inference ID (US) | `us.amazon.nova-lite-v1:0` (also `ca.`, `eu.`, `apac.`) | AWS Documentation MCP |
| Global inference ID | Not supported for Nova Lite | AWS Documentation MCP |
| Inputs / outputs | Text, image and video in; text out | AWS Documentation MCP |
| Context / max output | 300K tokens / 10K tokens | AWS Documentation MCP |
| Structured outputs (Bedrock feature) | **Not supported** | AWS Documentation MCP |
| APIs | Converse, Invoke, response streaming, guardrails, client-side tool calling | AWS Documentation MCP |
| US regions with in-region and geo support | us-east-1, us-east-2, us-west-2 | AWS Documentation MCP |
| Strands `BedrockModel` parameters | `model_id`, `region_name`, `temperature`, `top_p`, `max_tokens`, `streaming`, `boto_session`, `boto_client_config`, `guardrail_id`, `additional_request_fields` | strandsagents.com Amazon Bedrock model provider page (the AWS Documentation MCP covers AWS docs only, so this one was checked on the Strands site) |
| IAM permissions | `bedrock:InvokeModel`, `bedrock:InvokeModelWithResponseStream` | strandsagents.com |

**Model choice.** The default model is Amazon Nova 2 Lite through the US geo inference profile `us.amazon.nova-2-lite-v1:0`. This keeps requests inside US regions (the app handles photos of homes). The documented fallback is Amazon Nova Lite through `us.amazon.nova-lite-v1:0`, used when Nova 2 Lite is not enabled in the account. Both IDs are environment variables. `global.amazon.nova-2-lite-v1:0` is an alternative if data residency does not matter.

**Design consequences**

1. Neither model supports the Bedrock structured outputs feature. The agents ask for JSON only in the prompt, and the adapter validates the reply with Pydantic. Invalid output triggers the MOCK fallback (Requirement 6.5).
2. Model selection has three levels: primary model, then fallback model when the primary fails with an access or validation error (for example `AccessDeniedException` or a `ValidationException` saying the model is unavailable), then mock data. See section 4.3.
3. Default region is `us-east-1`. Both profiles are available there.
4. Bedrock access is not confirmed yet. Nothing in the MVP requires it, because MOCK_MODE is the default. Model access must be enabled in the Bedrock console before real mode works, and the AWS CLI can check it read-only before any deploy.

## 3. Architecture

```mermaid
flowchart LR
  subgraph Browser
    UI[React PWA<br/>Senior Home / Scam Shield / SafeHome Scan / Dashboard]
    TW[Three.js room twin]
    SP[Web Speech API<br/>speechSynthesis + SpeechRecognition]
    I18N[i18n EN/ES]
  end
  UI --- TW
  UI --- SP
  UI --- I18N
  UI -->|REST JSON / multipart| API[FastAPI routers]
  API --> ORCH[Orchestrator<br/>deterministic router]
  ORCH --> SEN[Senior agent]
  ORCH --> SCM[Scam agent]
  ORCH --> SCN[Scan agent]
  SEN --> AD[AI Adapter]
  SCM --> AD
  SCN --> AD
  AD -->|MOCK_MODE=true| MOCK[Deterministic mock data]
  AD -->|MOCK_MODE=false| BR[Strands BedrockModel<br/>Nova Lite]
  BR -. invalid output or error .-> MOCK
  API --> SVC[Domain services<br/>score, alerts, demo seed]
  SVC --> REPO[(Repository interface)]
  REPO --> SQL[SQLite]
  REPO -. stretch .-> DDB[DynamoDB]
  API --> IMG[Image store<br/>local disk / S3]
```

### Key decisions

| Decision | Choice | Reason |
|---|---|---|
| Orchestrator | Plain Python router, no LLM routing | The module is already known from the URL. Saves cost, latency and failure modes. |
| One agent per module | Senior, Scam, Scan, each a thin Strands `Agent` | Matches the steering docs and gives each module its own prompt and schema. |
| AI isolation | Single `AIAdapter` | One place for MOCK_MODE, fallback, timeouts and logging. |
| Hazard position | Enum of zones, mapped to 3D coordinates in the frontend | Nova Lite cannot produce reliable 3D coordinates. A fixed zone list is easy to validate and render. |
| Safety score | Computed in code, never by the model | Deterministic, testable, and monotonic (Requirement 3.4). |
| Speech | Browser APIs only | No audio leaves the browser (Requirement 7.9). |
| Auth | None in the MVP | Public demo (Requirement 8.5). Cognito is a stretch goal. |

## 4. Backend

### 4.1 Layout

```
backend/app/
  main.py              # FastAPI app, CORS, startup seed
  config.py            # Settings from env (pydantic-settings)
  api/                 # health.py, senior.py, scam.py, scan.py, alerts.py, demo.py
  agents/              # orchestrator.py, senior_agent.py, scam_agent.py, scan_agent.py, adapter.py
  mock/                # scam_samples.py, scan_samples.py, ack_messages.py
  models/              # schemas.py (Pydantic), enums.py
  repo/                # base.py (interface), sqlite.py, seed.py
  services/            # scoring.py, alerts.py, images.py
```

### 4.2 Configuration (environment variables)

| Variable | Default | Meaning |
|---|---|---|
| `MOCK_MODE` | `true` | `true` returns mock data and never calls AWS. |
| `BEDROCK_MODEL_ID` | `us.amazon.nova-2-lite-v1:0` | Primary model or inference profile used when MOCK_MODE is false. |
| `BEDROCK_FALLBACK_MODEL_ID` | `us.amazon.nova-lite-v1:0` | Used when the primary model is not enabled or not accessible. Set to empty to disable. |
| `AWS_REGION` | `us-east-1` | Region for Bedrock. |
| `BEDROCK_TIMEOUT_SECONDS` | `30` | Read timeout passed to `boto_client_config`. |
| `DATABASE_URL` | `sqlite:///./backend/data/guardian.db` | SQLite file. |
| `IMAGE_DIR` | `./backend/uploads` | Local image folder (S3 in AWS). |
| `CORS_ORIGINS` | `http://localhost:5173` | Allowed frontend origins. |

No secrets are stored in code. AWS credentials come from the default boto3 chain.

### 4.3 AI Adapter

```python
class AIResult(BaseModel, Generic[T]):
    data: T
    source: Literal["mock", "real", "fallback"]

class AIAdapter:
    async def check_scam(self, text: str, lang: Lang) -> AIResult[ScamResult]
    async def analyze_room(self, image: bytes, fmt: str, lang: Lang, sample_id: str | None) -> AIResult[ScanResult]
    async def acknowledge_mood(self, mood: int, lang: Lang) -> AIResult[MoodAck]
```

Flow of each method:

1. If `MOCK_MODE` is true, return the deterministic mock with `source="mock"`.
2. Otherwise call the matching Strands agent (primary model) with a timeout. If the call fails with an access or model-unavailable error and `BEDROCK_FALLBACK_MODEL_ID` is set, retry once with the fallback model and remember it for the rest of the process (the adapter reports `model_used`).
3. Parse the reply as JSON and validate it with the Pydantic model. Extra checks: scam risk is one of three values; a medium or high scam result has at least one red flag; hazard severity is 1 to 5; positions come from the zone enum.
4. On success return `source="real"`.
5. On any exception, timeout or validation error, log the error type without the content, return the mock with `source="fallback"`.

Mock selection is deterministic. Scam mock: keyword rules (urgent payment words, gift cards, links, requests for codes or passwords, "grandchild in trouble") map to high, medium or low. Scan mock: see section 4.3.1.

#### 4.3.1 Sample room photos and scan mock

The user provides two real photos in `backend/app/mock/samples/`: `room_cluttered.jpg` and `room_safe.jpg`. Until they are added, the repo ships generated placeholder images with the same file names (flagged in the README), and the user replaces them. The mock never depends on the image content for these two samples. It is keyed by sample ID or, for uploaded files, by the SHA-256 of the bytes:

| Input | Mock result |
|---|---|
| `room_cluttered` (or bytes matching its hash) | 5 hazards, score 49 (below 50, so an `unsafe_home` Alert is created): `loose_rug` severity 4 at `floor_center`, `clutter` severity 3 at `floor_left`, `cable` severity 3 at `floor_back`, `poor_lighting` severity 2 at `wall_right`, `unstable_furniture` severity 3 at `wall_left`. Fixes are short plain sentences. |
| `room_safe` (or bytes matching its hash) | 1 hazard, score 98: `poor_lighting` severity 1 at `wall_back`. |
| Any other upload | Hash modulo 3 picks one of three canned results (low, medium, high risk), so demos never return empty output. |

The hazard positions and types above are a first proposal. When the real photos arrive, they are reviewed and the mock hazards are adjusted so the markers match what is visible in each picture, then recorded in `mock/scan_samples.py` with a test that pins the expected hazards per sample. Mock texts exist in English and Spanish. `GET /api/scan/samples` returns both samples with `image_url` pointing to a static route for the files.

### 4.4 Strands agents

```python
from strands import Agent
from strands.models import BedrockModel
from botocore.config import Config

model = BedrockModel(
    model_id=settings.bedrock_model_id,        # us.amazon.nova-2-lite-v1:0 (fallback: us.amazon.nova-lite-v1:0)
    region_name=settings.aws_region,
    temperature=0.2,
    max_tokens=1500,
    streaming=False,
    boto_client_config=Config(read_timeout=settings.bedrock_timeout_seconds,
                              retries={"max_attempts": 2, "mode": "standard"}),
)
scam_agent = Agent(model=model, system_prompt=SCAM_PROMPT)
```

| Agent | Input | Output (JSON only) | Prompt rules |
|---|---|---|---|
| Senior | mood 1 to 5, language | `{ "message": str }` | Warm, one or two short sentences, no medical advice. |
| Scam | text, language | `{ "risk": "low|medium|high", "red_flags": [str], "action": str }` | Plain language, never accuse a named person, advise calling a trusted contact or the official number. |
| Scan | image block, language | `{ "hazards": [ { "type", "severity", "position", "fix" } ] }` | Only fall hazards, types and positions from fixed lists, no medical claims. |

The Scan agent receives the photo as a Converse image content block (`{"image": {"format": "jpeg", "source": {"bytes": ...}}}`) followed by a text block.

Every prompt includes: the answer language, "reply with a single JSON object and nothing else", and the safety rule "never give medical diagnoses or dosage advice".

### 4.5 Orchestrator

`Orchestrator` exposes `handle(module, payload)` and calls the right agent through the adapter. It also applies post-processing rules that do not belong to a model:

- After a mood: create a `low_mood` Alert when mood is 1.
- After a scan: compute the Safety Score; create an `unsafe_home` Alert when the score is below 50.
- Scam notify is explicit (user pressed the button), not automatic.

### 4.6 Safety Score

```
weight = {1: 2, 2: 5, 3: 10, 4: 16, 5: 25}
score  = max(0, 100 - sum(weight[h.severity] for h in hazards))
```

Properties (checked with Hypothesis):

- Always an integer in 0 to 100.
- No hazards gives 100.
- Adding a hazard never increases the score.
- Raising any hazard severity never increases the score.

### 4.7 Data model (SQLite behind a repository interface)

| Table | Columns |
|---|---|
| `seniors` | `id` (text, PK), `name`, `created_at` |
| `alerts` | `id` (int, PK), `senior_id`, `type` (`sos`, `low_mood`, `scam_high`, `unsafe_home`), `message`, `status` (`new`, `acknowledged`), `created_at`, `is_seed` (bool) |
| `moods` | `id`, `senior_id`, `value` (1 to 5), `created_at`, `is_seed` |
| `scans` | `id`, `senior_id`, `image_path`, `score`, `hazards_json`, `source`, `created_at` |

Timestamps are UTC ISO-8601 strings. `is_seed` marks seeded rows so reset can restore them.

```python
class Repository(Protocol):
    def get_senior(self) -> Senior | None
    def add_alert(self, a: NewAlert) -> Alert
    def list_alerts(self, limit: int = 50) -> list[Alert]
    def acknowledge_alert(self, id: int) -> Alert | None
    def add_mood(self, m: NewMood) -> Mood
    def list_moods(self, limit: int = 14) -> list[Mood]
    def add_scan(self, s: NewScan) -> Scan
    def seed_demo(self) -> None
    def reset_demo(self) -> None
```

### 4.8 Demo data (Requirement 8)

On startup, if there is no senior, `seed_demo()` inserts "Demo Senior (Margaret)", one mood per day for the previous 7 days with a fixed value pattern, and about 5 alerts of different types and statuses with fixed timestamps relative to a fixed anchor, so the seed is deterministic. Running it twice does nothing. `reset_demo()` deletes rows where `is_seed` is false and re-inserts the seed rows in one transaction.

### 4.9 API endpoints

All JSON under `/api`, except `/health`. `lang` is `"en"` or `"es"`.

| Method and path | Request | Response | Notes |
|---|---|---|---|
| `GET /health` | | `{ status, mode: "mock" \| "real", last_source }` | `mode` reflects MOCK_MODE. `last_source` is the last adapter source (`mock`, `real`, `fallback`). |
| `GET /api/senior` | | `{ id, name, demo: true }` | Drives the Demo label. |
| `POST /api/sos` | `{}` | `Alert` | Creates a `sos` alert. The confirmation happens in the UI. |
| `POST /api/mood` | `{ value: 1..5, lang }` | `{ mood, message, source, alert? }` | Stores mood, returns acknowledgement. |
| `GET /api/moods` | | `Mood[]` | Newest first. |
| `GET /api/alerts` | | `Alert[]` | Newest first. |
| `PATCH /api/alerts/{id}/ack` | | `Alert` | Sets status `acknowledged`. 404 if unknown. |
| `POST /api/scam/check` | `{ text, lang }` | `{ risk, red_flags, action, source }` | 422 when empty or over 5,000 characters. No AI call on invalid input. |
| `POST /api/scam/notify` | `{ text_excerpt }` | `Alert` | Creates `scam_high`. Excerpt is cut to 200 characters. |
| `GET /api/scan/samples` | | `{ id, name, image_url }[]` | Available when MOCK_MODE is true. |
| `POST /api/scan` | multipart `file`, `lang`, optional `sample_id` | `{ scan_id, score, hazards[], source, alert? }` | 415 for bad type, 413 over 5 MB. Magic bytes are checked, not only the extension. |
| `POST /api/demo/reset` | `{}` | `{ ok: true }` | Restores seeded data. |

Errors use one shape: `{ "error": { "code": str, "message": str } }` with a human-friendly message.

### 4.10 Input validation and security

- Text is trimmed, length limited, and never logged in full.
- Uploads are checked for size, MIME type and magic bytes. Files are renamed to a UUID and stored outside the web root. Images are not executed or served with user-controlled names.
- CORS is limited to configured origins.
- No secrets in code or logs. Logging records error types and request IDs only.
- Public demo: rate limit POST endpoints per IP (simple in-memory limiter, for example 30 requests per minute) to limit Bedrock cost when real mode is on.

## 5. Frontend

### 5.1 Layout

```
frontend/src/
  main.tsx, App.tsx          # router and layout
  pages/                     # SeniorHome.tsx, ScamShield.tsx, SafeHomeScan.tsx, Dashboard.tsx
  components/                # SosButton, SosConfirmDialog, MoodCheckin, ReadAloudButton, DictationButton,
                             # RiskBadge, HazardList, RoomTwin, ScoreGauge, AlertFeed, MoodList,
                             # LanguageSwitch, ModeIndicator, DemoBanner, EthicsNotice
  hooks/                     # useSpeechSynthesis, useSpeechRecognition, useApi
  i18n/                      # index.ts, en.json, es.json
  lib/                       # api.ts, formatScore.ts, hazardZones.ts
  styles/                    # tokens.css (sizes, contrast themes)
```

Routes: `/` Senior Home, `/scam`, `/scan`, `/dashboard`. A bottom navigation with four large labelled buttons is on every page. SOS is a fixed, always visible button.

### 5.2 Senior-friendly design

- CSS tokens: base font 20px (`1.25rem`), headings 28 to 36px, buttons at least 64x64px with 12px gaps.
- Two themes: standard and high contrast (toggle in the header). Contrast at least 4.5:1.
- One primary action per screen. Plain-word labels with an icon as a secondary hint.
- SOS flow: press, a modal with "Yes, send help" and "Cancel" (focus starts on Cancel to prevent accidents), then an `aria-live` confirmation and the emergency-services notice.
- Ethics notice component on every screen showing risk, hazards or mood output.
- `prefers-reduced-motion` disables 3D auto-rotation and transitions.

### 5.3 Speech (progressive enhancement)

- `useSpeechSynthesis()` wraps `window.speechSynthesis`. It returns `{ supported, speaking, speak(text, lang), stop() }`. `lang` maps `en` to `en-US` and `es` to `es-ES`. `ReadAloudButton` renders nothing when `supported` is false. A second press while speaking calls `stop()`.
- `useSpeechRecognition()` wraps `SpeechRecognition` or `webkitSpeechRecognition`. It returns `{ supported, listening, start(lang), stop(), transcript, error }`. `DictationButton` renders nothing when unsupported. Permission errors show a short kind message, and the textarea stays usable.
- Read-aloud text is built from the same data as the screen (for example `risk + red_flags + action`) through translation keys, so spoken and visible text always match.
- Nothing is sent to the server. Chrome's recognition may use a browser vendor service, which is noted in the README privacy section.

### 5.4 SafeHome Scan 3D twin

- `RoomTwin` uses react-three-fiber: a simple room (floor, three walls) built from boxes, orbit controls with limits, and one marker per hazard.
- `hazardZones.ts` maps the zone enum to coordinates:

| Zone | Placement |
|---|---|
| `floor_center`, `floor_left`, `floor_right`, `floor_back` | On the floor at the matching position |
| `wall_left`, `wall_right`, `wall_back` | On the matching wall at mid height |
| `doorway` | Front wall opening |
| `stairs` | Front-right corner |

- Marker colors follow severity (1 to 2 green-yellow, 3 orange, 4 to 5 red) and each marker also shows its number and a shape, so color is not the only signal (Requirement 3.6).
- `HazardList` is the text alternative and is always rendered next to or under the canvas. The canvas has an `aria-label` that points to the list.
- The page has a "Use sample photo" picker when `GET /api/scan/samples` returns items.

### 5.5 i18n

- `react-i18next` with `en.json` and `es.json`. Default language comes from the saved choice, then the browser language, then English. The choice is saved in `localStorage`. `fallbackLng` is `en`.
- Backend responses are requested in the current language through the `lang` field.
- The `i18n sync` hook compares the two JSON files and adds missing keys. A test fails when the key sets differ.

### 5.6 PWA

`vite-plugin-pwa` provides the manifest, icons and an app-shell service worker. API calls are not cached.

### 5.7 Mode indicator

`ModeIndicator` calls `/health` and shows "Demo data" and "Mock AI" or "Live AI". After a response with `source="fallback"` it shows "Live AI unavailable, showing sample result".

## 6. Error handling

| Case | Behavior |
|---|---|
| Invalid scam text or upload | 4xx with a friendly message, shown inline, no AI call |
| Bedrock error, timeout or invalid JSON | Adapter returns mock with `source="fallback"`, UI shows the small notice |
| Backend unreachable | UI shows a calm "We can't reach the server. Try again." message with a retry button. SOS shows an extra reminder to call local emergency services |
| Speech unsupported or blocked | Controls hidden or a short message, no blocking |

## 7. Testing strategy

| Layer | Tools | What |
|---|---|---|
| Backend unit and API | pytest, httpx `TestClient` | Every endpoint in MOCK_MODE, validation errors, seed idempotency, reset |
| Property tests | Hypothesis | Safety score range and monotonicity; scam output always low, medium or high with a reason when not low; seed determinism |
| Adapter fallback | pytest with a fake agent | Invalid JSON and exceptions give `source="fallback"` |
| Frontend | Vitest, Testing Library | Pages render, SOS confirm and cancel, speech buttons hidden when unsupported, i18n key parity |
| Frontend property tests | fast-check | `formatScore` for any integer input |
| Accessibility checks | `jest-axe` on main pages, manual size checks | Touch targets and font sizes against `accessibility.md` |

Correctness properties map to requirements: score range and monotonicity (R3.4), scam risk domain and reason (R2.2, R2.3), seed idempotency (R8.2), fallback (R6.5), speech hidden when unsupported (R1.12, R2.10).

## 8. Deployment notes (details come in Task 10)

- Frontend: static build on Amplify or S3. Backend: container on App Runner (or Lambda).
- Cloud sets `MOCK_MODE=false`, `AWS_REGION` and `BEDROCK_MODEL_ID`. The service role needs `bedrock:InvokeModel` for the chosen model only. If Bedrock is unreachable, the adapter falls back to mock.
- SQLite on ephemeral storage is acceptable for the demo because the seed recreates data on start. DynamoDB and S3 are stretch goals.
- No AWS resource is created without the user's explicit confirmation.

## 9. Open items for the user

1. Bedrock access to Nova 2 Lite and Nova Lite is not confirmed yet. Check read-only with the AWS CLI before any real-mode test.
2. Rate limit of 30 requests per minute per IP is an assumption.
3. The two mock hazard lists in 4.3.1 are provisional until the real photos are added.
