# Guardian Circle

**AI-powered, human-centered, closed-loop protection for independent living. Make the invisible visible.** Guardian Circle helps older adults and their Care Circle notice suspicious messages and possible room hazards, turn human-confirmed suggestions into assigned Actions, and preserve evidence through resolution and verification. It is a Kiroween 2026 Frankenstein-category project built with Kiro, React, FastAPI, Three.js, deterministic offline AI responses, and an optional Amazon Nova design that remains pending implementation.

Live demo: https://guardian-circle-dld9.onrender.com (free tier, first load may take ~1 minute to wake up)

No test credentials are needed. The public MVP is an intentionally labelled, no-login demo.

## The problem

Independent living can hide small concerns until they become urgent: a loose rug is easy to overlook, a scam message creates pressure, and a family member cannot see what changed from a distance. Many tools stop after producing an AI result. Guardian Circle keeps a human in control and closes the loop from observation to Action, assignment, resolution, and evidence-based verification.

## Features

### Senior Home and SOS

- Senior-mode typography and large touch targets.
- Fixed, text-labelled SOS control with a Cancel-first confirmation step.
- Idempotent backend persistence: retries do not duplicate Alerts.
- “Sent to your Care Circle” appears only after the dashboard Alert is persisted.
- Offline or failed requests show: **“Not sent – call emergency services now: 000.”**
- Guardian Circle does not contact emergency services, send SMS, or dispatch responders.

### Scam Shield

- Paste an SMS, email, or call description up to 5,000 characters.
- Deterministic checks for urgency, links, credential requests, bank details, gift cards, and cryptocurrency.
- Untrusted text is JSON-encoded and nonce-delimited; the model boundary has no state-changing tools.
- Results never call a message “safe.” Low risk says: “No strong warning signs found. Verify through an official channel.”
- A high-risk result creates an Action only after the user presses **Ask my family for help**.

### SafeHome Scan

- Analyze the included safe or cluttered sample, or upload a JPEG/PNG up to 5 MB.
- Validated Observations include severity, fix, coarse room zone, and a normalized bounding box from 0–1000.
- Matching numbered markers appear on the uploaded photo, in the text list, and in an **Approximate room layout**.
- The primary progress measure uses plain words, such as “5 open observations → 2 open observations.”
- The Open observations index is secondary. Lower is better; 0 means no open observations.
- Each Observation becomes an Action only through an explicit human choice.

### Care Dashboard Action Board

- Pending, Resolved, and Verified columns, plus the Alerts feed.
- Status-specific controls enforce `detected → confirmed → assigned → resolved → verified`, with terminal dismissal from detected.
- Immutable history records the actor, status, timestamp, note, and scan evidence.
- Scam verification requires a Caregiver note describing the independently found official channel.

### Same-Room re-scan verification

- Every Scan belongs to a stable Room.
- A resolved room Action is verified only when a later scan of that Room no longer reports the linked Observation.
- If it remains visible, the Action stays resolved and gains a failed-verification history event.
- Fallback demo data cannot verify a non-demo Action.

## Architecture

```mermaid
flowchart LR
  subgraph Browser
    UI[React 18 PWA shell]
    PHOTO[Numbered photo overlay]
    LAYOUT[Three.js approximate layout]
    BOARD[Closed-loop Action Board]
  end

  UI --> API[FastAPI REST API]
  PHOTO --> API
  LAYOUT --> API
  BOARD --> API

  API --> RULES[Deterministic scam and safety rules]
  API --> ADAPTER[AI adapter boundary]
  ADAPTER -->|MOCK_MODE=true| MOCK[Deterministic demo results]
  ADAPTER -. Task 13 pending .-> N2[Amazon Nova 2 Lite]
  N2 -. planned fallback .-> N1[Amazon Nova Lite]

  API --> DOMAIN[Action state machine and re-scan matching]
  DOMAIN --> REPO[Repository interface]
  REPO --> SQLITE[(SQLite)]
  API --> FILES[Local images / future S3]
```

The Render image builds the frontend and serves its static files and the API from one FastAPI process. SQLite and uploaded files are ephemeral on the free deployment.

## Honest Source states

Every Scam Shield and SafeHome result carries visible provenance:

| Source | Visible label | Meaning |
|---|---|---|
| `mock` | **Demo result** | Deterministic local/demo data; no AWS request. |
| `real` | **Live AI** | Reserved for validated live-model output. Task 13 is pending, so the current app does not produce this in normal use. |
| `fallback` | **Demo result** plus **“AI analysis unavailable, showing demo data”** | Live analysis was requested but unavailable or invalid; deterministic demo data is shown instead. |

Deterministic Scam rules always establish the minimum risk and cannot be lowered by a model response. Invalid JSON or bounding boxes never become a silently accepted live result.

## MOCK_MODE

`MOCK_MODE=true` is the default locally, in Docker, and in `render.yaml`. It makes every AI-shaped response deterministic, repeatable, and usable without AWS credentials. Scam text still passes through deterministic rules, and sample/upload results use fixed or hash-selected Observation sets. The UI labels each result **Demo result**.

`MOCK_MODE=false` does **not** currently enable Bedrock. Task 13, including Strands Agents and the Nova 2 Lite → Nova Lite chain, remains pending and no real AWS call has been made.

## Run locally in under 5 minutes

Requirements: Python 3.12+, [uv](https://docs.astral.sh/uv/), Node.js, and npm.

```bash
git clone https://github.com/ArbeyAragon/KIRO.git guardian-circle
cd guardian-circle

cd backend
uv sync
cd ../frontend
npm ci
cd ..

bash scripts/dev.sh
```

Open:

- App: <http://127.0.0.1:5173>
- API health: <http://127.0.0.1:8000/health>
- Swagger UI: <http://127.0.0.1:8000/docs>

The script runs FastAPI and Vite in MOCK_MODE. No credentials are needed.

Run the services separately if preferred:

```bash
# Terminal 1
cd backend
MOCK_MODE=true uv run uvicorn app.main:app --host 127.0.0.1 --port 8000

# Terminal 2
cd frontend
npm run dev
```

## Tests

```bash
cd backend && uv run pytest
cd ../frontend && npm test
npm run build
npm audit
```

Property tests use Hypothesis in the backend and fast-check in the frontend.

## Docker

The root `Dockerfile` builds the frontend and serves it with FastAPI in one non-root container.

```bash
docker build -t guardian-circle:render .
docker run --rm -p 10000:10000 \
  -e PORT=10000 \
  -e MOCK_MODE=true \
  guardian-circle:render
```

Open <http://127.0.0.1:10000>. Health: <http://127.0.0.1:10000/health>.

## Free Render deployment

`render.yaml` defines one free Docker web service, no paid database or disk, `MOCK_MODE=true`, and `/health` as the health check.

1. In Render, choose **New → Blueprint**.
2. Select this public GitHub repository.
3. Confirm service `guardian-circle`, runtime Docker, and plan Free.
4. Apply the Blueprint and wait for the first cold start.
5. Replace `<RENDER_URL>` above after deployment.

Render injects `PORT`; the container defaults to `10000` elsewhere. The free service can sleep, so the first request may take about one minute. **The demo database resets when the free instance restarts or is replaced; deterministic demo data is re-seeded automatically on startup.** Uploaded demo files are also ephemeral.

## For judges: two-minute test script

1. **Senior Home and SOS (20 seconds)**
   - Open the app; note the **Demo** and **Mock AI** indicators.
   - Press **SOS – Ask for help**. Confirm that keyboard focus starts on **Cancel**.
   - Press **Yes, send help**. Wait for **Sent to your Care Circle** and an Alert reference.
   - This means the shared dashboard persisted the Alert; it does not contact emergency services.

2. **Scam Shield (30 seconds)**
   - Open **Scam Shield**.
   - Paste: `URGENT: Your bank account will be locked today. Send your one-time code and pay with a gift card at https://bank-check.example.`
   - Press **Check this message**.
   - Confirm **High risk**, deterministic warning signs, and the visible **Demo result** label.
   - Press **Ask my family for help**; confirm it was added to the Action Board.

3. **SafeHome Scan (35 seconds)**
   - Open **SafeHome Scan** and keep **Living room** selected.
   - Press **Analyze Cluttered**.
   - Check the numbered photo boxes, matching Observation list, **Approximate room layout**, plain-word observation count, secondary index, disclaimer, and **Demo result**.
   - On the loose-rug Observation, press **Create action**.

4. **Resolve and verify (35 seconds)**
   - Open **Care Dashboard**. In Pending, open the room Action.
   - Press **Confirm**, then **Assign** it to `Alex`, then **Mark resolved** with a short note.
   - Return to **SafeHome Scan** and press **Analyze Safe**. The same-Room re-scan no longer reports the loose rug.
   - Return to **Care Dashboard** and confirm the Action moved to Verified with `system_rescan` evidence in its history.

## Responsive screenshots

Task 19 verifies every route at 375×812, 768×1024, and 1440×900. The mobile and desktop captures are committed below; [`responsive-check.json`](docs/screenshots/responsive-check.json) records the measured widths and fixed-navigation clearance.

| Route | Mobile | Desktop |
|---|---|---|
| Senior Home | [375px](docs/screenshots/home-mobile.png) | [1440px](docs/screenshots/home-desktop.png) |
| Scam Shield | [375px](docs/screenshots/scam-mobile.png) | [1440px](docs/screenshots/scam-desktop.png) |
| SafeHome Scan | [375px](docs/screenshots/scan-mobile.png) | [1440px](docs/screenshots/scan-desktop.png) |
| Care Dashboard | [375px](docs/screenshots/dashboard-mobile.png) | [1440px](docs/screenshots/dashboard-desktop.png) |

## Known limitations

- **Approximate layout:** the 3D room is generic coarse-zone visualization, not reconstruction, measured geometry, or a digital twin.
- **Open observations index:** an illustrative weighted count from 0–100; it is not a fall-risk probability, inspection, or safety certification.
- **Sample illustrations:** the bundled `room_safe.jpg` and `room_cluttered.jpg` are paired photorealistic demo rooms generated with AI (1536×1024), with objects aligned to the pinned bounding boxes. They are demo assets, not photos of a real home, and are not evidence about one.
- **Browser speech privacy:** read-aloud and dictation are planned in Task 14.2 and are not currently implemented. If browser speech recognition is enabled later, the browser vendor may process audio; Guardian Circle must not send audio to its backend.
- **Bedrock pending:** Nova model IDs and configuration were researched, but Task 13 is unchecked. There is no real Strands/Bedrock provider and no paid AWS inference has been run.
- **No authentication:** the public MVP has one seeded Senior and client-asserted actor roles. Do not enter real private care data.
- **Ephemeral deployment:** free Render storage can reset SQLite and uploaded images.
- **Local-only dismissal:** dismissing a room suggestion currently changes frontend state only and is not an audited persisted decision.
- **SOS scope:** SOS writes to this app’s dashboard only. It does not call `000`, notify emergency services, or send external caregiver notifications.

## Documentation

- [API reference](docs/api.md)
- [Evaluation status](docs/evaluation.md)
- [How Kiro was used](docs/kiro-usage.md)
- [Requirements](.kiro/specs/guardian-circle-mvp/requirements.md)
- [Design](.kiro/specs/guardian-circle-mvp/design.md)
- [Implementation tasks](.kiro/specs/guardian-circle-mvp/tasks.md)

## License

[MIT](LICENSE) © 2026 Arbey Aragon.
