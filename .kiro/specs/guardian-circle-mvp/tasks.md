# Implementation Plan: Guardian Circle MVP

**Positioning:** AI-powered, human-centered, closed-loop protection for independent living. Make the invisible visible.

Scope: 36-hour hackathon MVP. MOCK_MODE is the default locally; real Bedrock Nova in the cloud with MOCK fallback.

## Priority and execution rules

- **P0 must ship:** Tasks 1-13 and 16. If time is short after Task 13, jump directly to Task 16.
- **P1 improves evidence and accessibility:** Task 14 subtasks and Task 15 subtasks. Trim these before any P0 task.
- **P2 is optional:** Tasks 17-18.
- Tasks 1-3 are complete and remain complete after this review.
- Every implementation task/subtask is one commit. Run its listed tests and the existing suite before checking it off. Never check off a failing task.
- All files, code, docs and commits are English. Only localized UI resources contain Spanish.
- Never create AWS resources, deploy, run paid Bedrock inference or run the real-mode evaluation without explicit user confirmation.
- Before Task 13's first real Bedrock call, stop and ask the user.

## Completed foundation

- [x] 1. Backend skeleton with MOCK_MODE and health endpoint
  - FastAPI app, environment configuration, AI Adapter boundary, CORS, standard error envelope and `/health`.
  - **Tests added:** settings defaults, mock/real health states and 404 error shape.
  - _Requirements: 6.1, 6.8, 6.9_

- [x] 2. Repository, SQLite and deterministic demo seed
  - Repository protocol, SQLite schema, one demo Senior, Alerts, moods and reset endpoint. Later tasks extend the schema/seed with Rooms, scans and Actions.
  - **Tests added:** seed content/order, idempotent deterministic seed (Hypothesis), reset and demo endpoints.
  - _Requirements: 9.1, 9.2, 9.3, 9.4_

- [x] 3. Frontend skeleton running end to end
  - React/Vite/TypeScript shell, routes, EN/ES resource foundation, Senior design tokens, health/Demo indicators, API proxy and local start script.
  - **Tests added:** connected shell, navigation, Mock AI/Demo labels, 20px/64px tokens; production build and dependency audit.
  - _Requirements: 1.1, 6.6, 9.4_

## P0 closed-loop MVP

- [x] 4. Honest SOS delivery with idempotency
  - Extend Alerts with unique idempotency keys and add the repository lookup/return path.
  - Implement `POST /api/sos`: persist one Alert and return `{ alert, delivery: "persisted" }`; the same key returns the same body.
  - Add fixed SOS, confirmation dialog and delivery state. Show "Sent to your Care Circle" only after the confirmed response. For network, timeout or offline failure show "Not sent – call emergency services now: 000"; explain that Care Circle means this dashboard, not emergency services.
  - Add shared `EthicsNotice`.
  - **Tests added:** pytest success and duplicate retries create exactly one Alert; missing/malformed key; newest-first feed. Vitest confirm/cancel, initial focus on Cancel, offline and rejected request states, and property/test assertion that delivered copy never appears without a backend confirmation containing an Alert ID.
  - _Requirements: 1.2-1.9, 9.5_

- [x] 5. Closed-loop Action domain, history and transition API
  - Add `actions`, `action_history` and `idempotency_records`; extend repository protocol and deterministic seed with Pending, Resolved and Verified demo Actions.
  - Implement the ordered state machine and terminal dismissal in `services/actions.py`.
  - Implement explicit Action creation, list/detail and transition endpoints. Agents receive no write tools.
  - Require actor/evidence rules; hazard verification is unavailable until Task 12. Scam verification requires a Caregiver note describing the official channel.
  - **Tests added:** repository/API tests for create/list/history; 409 and no mutation for invalid transitions; immutable ordered history. Hypothesis generates statuses/transitions and proves only the allowed flow succeeds. Retrying create or transition with the same key never duplicates an Action or history entry.
  - _Requirements: 4.1-4.11, 9.1, 9.5_

- [x] 6. Scam Shield rule engine, injection boundary and API
  - Add deterministic rules for urgency, codes/passwords, bank details, gift card/crypto and links, with the documented risk floor.
  - Add `scam_checks` storage using input hash and redacted excerpt. Implement `POST /api/scam/check`; it cannot create Actions or Alerts.
  - Add deterministic EN/ES demo results and Source object. Define the no-warning copy exactly and never use "safe".
  - Build the Strands prompt boundary/schema now, but use fake/no-network model calls until Task 13. JSON-encode and nonce-delimit untrusted text; Scam agent tools remain empty.
  - **Tests added:** known fictional scam/legitimate examples, 1-5,000 character validation, rule floor cannot be lowered, no "safe" copy. Hypothesis with arbitrary/injected instructions proves schema remains fixed and analysis creates zero Actions. Invalid model output is never returned as `source.kind=real` or silently converted to a live low result.
  - _Requirements: 2.1-2.9, 2.12, 6.1-6.7_

- [x] 7. Scam Shield UI and explicit family Action
  - Replace placeholder with text area, counter, result, deterministic rule evidence, warning signs, recommended step and mandatory Source badge/fallback notice.
  - Low copy is "No strong warning signs found. Verify through an official channel." High risk shows "Ask my family for help"; this explicit action creates one detected Action with an idempotency key.
  - Do not add screenshot upload yet (P2 Task 18).
  - **Tests added:** submit/render all risk levels, source labels, exact low copy, fallback warning, high-only family button, double click/retry produces one Action, and pasting/submitting alone never calls Action creation.
  - **Demo:** analyze injected/high-risk fictional text, see rules plus explanation, explicitly ask family, and see one detected Action.
  - _Requirements: 2.6-2.12, 4.1, 6.6, 6.7_

- [x] 8. Observation models, bounding boxes, index and sample data
  - Add Room, Scan and Observation schemas/tables. Validate bounding boxes in 0-1000 with positive width/height; reject rather than clamp invalid live output.
  - Implement Open observations index over unresolved severities. Rename all former score concepts; add exact illustrative disclaimer.
  - Add temporary `room_cluttered.jpg` and `room_safe.jpg` placeholders and deterministic Observations/bboxes from design 4.7. Replace/adjust when user photos arrive.
  - **Tests added:** pinned sample Observations/index. Hypothesis: index always 0-100, resolving/dismissing an Observation never increases it, adding/increasing open severity never lowers it; validated bboxes always stay in 0-1000 and satisfy x1<x2/y1<y2, invalid boxes fail.
  - _Requirements: 3.3, 3.4, 3.7-3.10_

- [x] 9. SafeHome Scan API and persistence
  - Implement Room creation/list and `POST /api/rooms/{room_id}/scans` for multipart JPEG/PNG or sample ID; validate 5 MB, MIME and magic bytes before AI.
  - Persist image with UUID name, Scan, Observations, index and Source. Analysis has no Action side effect.
  - Add Scan detail/list endpoints and deterministic upload hashing for demo results.
  - **Tests added:** valid samples/uploads, spoofed extension, unsupported/oversize, unknown Room, stable persistence, valid Source and no Action creation. Invalid Nova JSON/bbox becomes labelled fallback, never a partial live scan.
  - _Requirements: 3.1-3.4, 3.7-3.10, 6.2-6.7_

- [x] 10. Photo markers and Approximate room layout UI
  - Build SafeHome page with Room selection, sample picker/upload, Source/fallback UI, Open observations index/disclaimer and accessible Observation list.
  - Add SVG `viewBox="0 0 1000 1000"` numbered boxes/markers over the uploaded photo.
  - Add react-three-fiber **Approximate room layout** with matching Observation numbers and coarse zone placement. Never use reconstruction, digital twin or safety certification copy.
  - Show the open-observation count as the primary progress measure in plain words (for example, "5 open observations → 2 open observations"). State explicitly that lower is better and 0 means no open observations; keep the numeric index secondary.
  - Each Observation offers explicit "Create action" and "Dismiss suggestion" controls; only Create calls the Action API.
  - **Tests added:** shared numbering across photo/list/3D, exact layout/disclaimer labels, WebGL text fallback, source labels and create/dismiss side effects. fast-check: bbox-to-overlay conversion stays within 0-100%; any index formatter input is clamped/displayed as 0-100.
  - **Demo:** analyze cluttered sample, see five matching markers, index 51, create one detected Action.
  - _Requirements: 3.5-3.10, 4.1, 8.5_

- [x] 11. Care Dashboard Action Board and Alerts feed
  - Replace dashboard placeholder with Pending, Resolved and Verified columns plus existing newest-first Alerts feed.
  - Cards show exact status, kind, assignee, age, source link and valid next actions. Detail view shows immutable ordered history and confirmation dialogs.
  - Add assignment/resolve/Scam verification flows; hazard verification remains re-scan only.
  - **Tests added:** API filter/order and frontend column mapping, empty states, source links, history order, allowed buttons only, dismiss confirmation. fast-check: for every Action status, UI offers only transitions allowed by the state map.
  - _Requirements: 4.2-4.10, 5.1-5.7_

- [x] 12. Same-Room re-scan verification
  - Add `previous_scan_id`, Observation fingerprint and matching service (same type plus IoU >=0.20 or same coarse zone).
  - Re-scan resolved hazard Actions: absence in a successful same-Room scan transitions to verified with evidence; presence keeps resolved and appends a failed-verification history event. A fallback scan cannot verify non-demo data.
  - Add minimal Re-scan entry point and verification outcome on SafeHome and Action detail. Full visual before/after is P1 Task 14.3.
  - **Tests added:** same/different Room, before/after ordering, IoU boundaries, present/absent outcomes, immutable evidence links and fallback prohibition. Hypothesis: arbitrary valid boxes keep matching deterministic; a hazard Action reaches verified only through qualifying same-Room absence.
  - _Requirements: 3.11-3.13, 4.9_

- [ ] 13. Real Bedrock path with honest fallback
  - Add Strands Nova 2 Lite primary and Nova Lite model fallback with timeout/retries. Scam uses untrusted-data prompt and no tools; Scan requests validated Observations and bboxes.
  - Implement Source contract for real/mock/fallback, `model_used` health state and prominent frontend fallback message.
  - **Tests added (no AWS):** fake model valid output -> Live AI; access error -> Nova Lite; all errors/invalid JSON/schema/bbox -> Demo result plus exact fallback message; mock mode never constructs AWS client; deterministic scam rules still set the floor.
  - **STOP before a real call:** ask the user. After approval, run read-only identity/model-access checks, then one minimal Scam and one image call; record result without secrets. Do not mark complete with an unlabelled failure.
  - _Requirements: 2.2-2.6, 3.3-3.4, 6.1-6.9_

## P1 support and evidence (trim before P0)

- [ ] 14.1 Minimal mood check-in
  - Add five labelled choices, storage, kind acknowledgement and one idempotent low-mood Alert for value 1.
  - **Tests added:** API 1-5 validation, Alert iff value 1, retry no duplicate; UI labels/live acknowledgement.
  - _Requirements: 1.10, 1.11_

- [ ] 14.2 Read aloud and Scam dictation
  - Add progressive `speechSynthesis` on Senior Home, sourced Scam results and SafeHome results; second press stops. Add SpeechRecognition dictation that only fills text and never submits/creates an Action.
  - **Tests added:** supported/unsupported/denied states, current language, stop behavior and no state-changing side effects.
  - _Requirements: 1.12, 2.10, 2.13, 3.14, 8.6, 8.7_

- [ ] 14.3 Before/after scan comparison
  - Add side-by-side photos, matched/resolved/new numbered Observations and index delta for two scans of one Room.
  - **Tests added:** comparison endpoint and UI ordering, same-Room validation, accessible labels, resolved/new marker mapping.
  - _Requirements: 3.11-3.13_

- [ ] 15.1 Scam evaluation script and report
  - Add `backend/eval/run_eval.py`, fictional cases (~10 scam, ~10 legitimate), precision/recall/valid-JSON metrics and `docs/evaluation.md` writer. It must never create Actions/Alerts.
  - **Tests added:** metric math including zero denominators, case count/categories, deterministic MOCK output and markdown generation. Real run requires user confirmation.
  - _Requirements: 10.1-10.5_

- [ ] 15.2 Accessibility hardening
  - Review all screens against `.kiro/steering/accessibility.md`: high contrast, focus, landmarks, 20px/64px, reduced motion, live regions and text alternatives.
  - **Tests added:** jest-axe on P0 routes, keyboard SOS/Action flows, focus after async states, size token checks and no color-only markers.
  - _Requirements: 8.1-8.7_

- [ ] 15.3 Public-demo rate limit and privacy logging
  - Add configurable in-memory POST rate limit and ensure logs never contain full Scam text or image names supplied by users.
  - **Tests added:** 429 after configured threshold, independent clients, health unaffected and secret/full-message absence in captured logs.
  - _Requirements: 6.9_

## P0 documentation and presentation

- [x] 16. Documentation, license, Kiro evidence and custom agent
  - Write final `README.md`, `docs/api.md`, `docs/evaluation.md` (or clearly mark real evaluation pending), `docs/kiro-usage.md`, MIT `LICENSE` and `.kiro/agents/care-reviewer.md` (the supported Kiro Markdown custom-agent format).
  - README covers MOCK_MODE, honest Source states, sample-photo replacement, approximate-layout/index limitations, browser speech privacy and local run in under 5 minutes.
  - `docs/kiro-usage.md` records concrete evidence: steering/spec paths; the closed-loop, bbox, Source, prompt-injection and evaluation changes from the external acid-test review; which hooks ran and which failures they caught; Nova model facts verified through the AWS Documentation MCP; property tests; and at least one named bug found and fixed with Kiro (for example the Starlette 404 handler or Vitest DOM cleanup/build artifact issue).
  - Confirm `.kiro/` is tracked. Run full suites, production build, dependency audit and fresh-clone MOCK_MODE smoke test.
  - **Tests added:** no new product test; all existing tests/build/audit must pass. Validate documentation links/files with a small script or manual checklist.
  - _Requirements: all; especially honest limitations and hackathon evidence_

## P2 optional polish

- [ ] 17. EN/ES switch polish
  - Persist language, complete localized backend demo responses and check Spanish layout/overflow. Keep key parity mandatory even if this task is deferred.
  - **Tests added:** EN/ES key parity, switch/persistence/fallback and both-language source/emergency/disclaimer copy.
  - _Requirements: 7.1-7.5_

- [ ] 18. Scam screenshot input through Nova vision
  - Add optional JPEG/PNG screenshot input with the same limits, injection boundary, deterministic rules over extracted text, Source labels and no automatic Action.
  - **Tests added:** image validation, mocked vision schema, fallback label and explicit-only Action creation.
  - _Requirements: 2.14_

- [x] 19. Responsive UI polish
  - Rework the global shell mobile-first: compact header and bottom tabs below 768px, useful two-column layouts at tablet widths, and a left sidebar with centered max-width content at 1024px and above. Keep one accessible navigation, high contrast, 20px body text, 64px targets, keyboard focus and reduced motion. Keep SOS visible in normal layout without covering content.
  - Turn Senior Home into a usable launch surface with date, large SOS, three module tiles and a summary from existing Actions, Alerts and Scan APIs.
  - Polish Scam Shield with fictional example chips, icon+text risk states and flatter result/action presentation without changing analysis or Action behavior.
  - Replace flat sample images with clear illustrated rooms aligned to the pinned bounding boxes. Synchronize selected photo marker, Observation list and lazy-loaded low-poly Three.js room pins.
  - Make SafeHome photo/list responsive, style upload/drop interaction, use correct open-observation plurals and preserve honest Source/index disclaimers.
  - Add Dashboard stats, icon+text status chips, mobile segmented board tabs, desktop columns, Title Case Alert labels and human-readable dates.
  - Save mobile and desktop screenshots for every route under `docs/screenshots/` and link them from README.
  - **Tests:** shell/navigation/SOS labels, Home summary, Scam examples, plurals, marker/list/3D selection, Dashboard tabs/stats/labels, no-overflow browser checks at 375x812, 768x1024 and 1440x900; full backend/frontend suites and production build.

## After local P0 (separate approval)

- Create and push a public GitHub repository with `.kiro/` visible.
- Write `AWS_DEPLOY.md` only after local P0 is verified. Deploy frontend to Amplify/S3 and backend to App Runner/Lambda only with explicit approval before every resource/cost action.
- Cloud uses Nova 2 Lite, Nova Lite fallback and visibly labelled demo fallback; production persistence/auth extensions are DynamoDB, S3 and Cognito.
- Record the public demo video (<3 minutes), complete Devpost, and optionally publish the LinkedIn post.
