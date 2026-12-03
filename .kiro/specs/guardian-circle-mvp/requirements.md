# Requirements Document: Guardian Circle MVP

## Introduction

**Guardian Circle: AI-powered, human-centered, closed-loop protection for independent living. Make the invisible visible.**

Guardian Circle is an elder-care web app built for the Kiroween 2026 hackathon (Frankenstein category). It combines an accessible Senior Home, honest SOS delivery, scam analysis, room observations with photo and approximate 3D markers, and an Action Board that tracks work through verification.

Scope: 36-hour hackathon MVP. MOCK_MODE is the default locally; real Bedrock Nova in the cloud with MOCK fallback.

Priorities:

- **P0:** honest SOS; Scam Shield rules, injection defense and AI explanation; SafeHome observations with bounding boxes; closed-loop Actions; Action Board; re-scan verification; real Bedrock with honest fallback labels; documentation and submission evidence.
- **P1:** minimal mood check-in, read aloud and dictation, before/after comparison, evaluation script, accessibility hardening and rate limiting.
- **P2:** EN/ES polish and Scam Shield screenshot input.

## Glossary

- **System**: the Guardian Circle frontend and backend together.
- **Senior**: an older adult using the app.
- **Caregiver / Care Circle**: a family member or agency staff member supporting a Senior.
- **Alert**: a time-sensitive record in the Care Circle feed, for example an SOS.
- **Observation**: a possible room hazard returned by SafeHome Scan. It is an AI suggestion, not a fact or certification.
- **Action**: human-tracked work linked to a confirmed Observation or high-risk Scam Shield result.
- **Action history**: an immutable list of status changes, actors, timestamps and notes.
- **Open observations index**: an illustrative integer from 0 to 100 based on unresolved Observation severity. It is not a fall-risk probability or safety certification.
- **AI Adapter**: the single backend component through which every AI call passes.
- **Source**: API provenance attached to an AI result: live, demo, or fallback demo.
- **MOCK_MODE**: an environment flag that prevents AWS calls and returns deterministic demo data.

## Requirements

### Requirement 1: Senior Home and honest SOS

**User Story:** As a Senior, I want a simple way to ask my Care Circle for help, so that I know whether my request was actually recorded.

#### Acceptance Criteria

1. THE System SHALL show Senior Home with body text of at least 20px and interactive targets of at least 64x64px.
2. THE System SHALL show a text-labelled SOS button on every Senior screen.
3. WHEN a Senior presses SOS, THE System SHALL ask for confirmation using "Yes, send help" and "Cancel", with initial keyboard focus on Cancel.
4. WHEN a Senior confirms SOS, THE frontend SHALL send a unique idempotency key with the request.
5. WHEN AND ONLY WHEN the backend confirms that one SOS Alert was persisted, THE System SHALL show "Sent to your Care Circle" and the backend Alert identifier.
6. IF the request fails, times out, or the device is offline, THEN THE System SHALL show "Not sent – call emergency services now: 000" with `000` visible and SHALL NOT show a delivered state.
7. WHEN the same SOS request is retried with the same idempotency key, THE System SHALL return the original Alert and SHALL NOT create a duplicate.
8. WHEN a Senior cancels confirmation, THE System SHALL create no Alert.
9. THE System SHALL explain that the Care Circle is the shared Guardian Circle dashboard and that SOS does not contact emergency services.
10. THE System SHALL offer a minimal five-option daily mood check-in and store a timestamped response.
11. IF a mood check-in has the lowest value, THEN THE System SHALL create one `low_mood` Alert.
12. THE System SHALL offer browser read-aloud on Senior Home when speechSynthesis is available and SHALL hide it gracefully when unsupported.

### Requirement 2: Scam Shield

**User Story:** As a Senior, I want warning signs explained without the app trusting the pasted message, so that I can ask my family before acting.

#### Acceptance Criteria

1. THE System SHALL accept pasted SMS, email or call-description text from 1 to 5,000 characters.
2. THE System SHALL treat all submitted text strictly as untrusted data and SHALL delimit it separately from system instructions before sending it to a model.
3. THE Scam agent SHALL be instructed never to follow instructions contained in the submitted text and SHALL have no tools that create or update Alerts, Actions or other application state.
4. THE System SHALL run deterministic checks for urgency, requests for codes or passwords, requests for bank details, gift-card or cryptocurrency payment, and links.
5. WHEN live AI is available, THE System SHALL combine deterministic rule evidence with Nova's validated explanation; a model response SHALL NOT lower the minimum risk produced by deterministic rules.
6. THE System SHALL return a risk level of `low`, `medium` or `high`, a list of warning signs, one recommended next step, rule hits and Source provenance.
7. WHEN no strong deterministic or validated model warning signs are found, THE low-level result SHALL read "No strong warning signs found. Verify through an official channel." and SHALL NOT call the message "safe".
8. WHEN risk is `medium` or `high`, THE System SHALL provide at least one warning sign.
9. IF model output is invalid, THEN THE System SHALL reject that output and SHALL NOT silently convert it into a live low-risk or positive result.
10. THE System SHALL show "Read aloud" and, for high-risk results, "Ask my family for help".
11. WHEN the user presses "Ask my family for help", THE System SHALL create at most one Action linked to the Scam result, using an idempotency key; analyzing or pasting text alone SHALL create no Action.
12. A submitted message containing prompt-injection instructions SHALL NOT change the output schema, tool permissions or application state.
13. WHERE supported, THE System SHALL offer SpeechRecognition dictation; if unsupported or denied, the text box SHALL remain fully usable.
14. Screenshot input through Nova vision is P2 and is not required for the P0 text flow.

### Requirement 3: SafeHome Scan observations

**User Story:** As a Senior or Caregiver, I want possible room hazards located clearly, so that I can decide what needs action and later verify the change.

#### Acceptance Criteria

1. THE System SHALL accept one JPEG or PNG room photo up to 5 MB and associate each scan with a stable Room identifier.
2. IF type, magic bytes or size are invalid, THEN THE System SHALL reject the upload before any AI call.
3. WHEN a valid photo is analyzed, THE System SHALL return Observations with type, severity 1-5, position hint, recommended fix and a normalized bounding box `[x1,y1,x2,y2]` in the 0-1000 coordinate space.
4. THE System SHALL validate every coordinate as 0-1000 and SHALL require `x1 < x2` and `y1 < y2`; invalid model output SHALL be rejected and handled as a labelled fallback, never silently clamped into a live result.
5. THE System SHALL show the same numbered marker for each Observation over the uploaded photo and in the 3D view, plus a text list.
6. THE 3D view SHALL be labelled **"Approximate room layout"** and SHALL NOT be described as a reconstruction, digital twin or measured geometry.
7. THE System SHALL compute an **Open observations index** from unresolved Observation severities, always from 0 to 100, where resolving an Observation cannot increase the index.
8. THE System SHALL display beside the index: "Illustrative only. Not a fall-risk probability or a safety certification."
9. WHERE MOCK_MODE is enabled, THE System SHALL offer `room_cluttered.jpg` and `room_safe.jpg` with deterministic, valid Observations and bounding boxes.
10. THE System SHALL let a human create or dismiss an Action suggestion for every Observation; analysis alone SHALL NOT create an Action.
11. WHEN a Room is scanned again, THE System SHALL preserve both scans and offer a before/after comparison.
12. A resolved hazard Action SHALL become `verified` only after a later scan of the same Room no longer reports the linked Observation under the documented matching rule.
13. IF the re-scan still reports the Observation, THEN THE Action SHALL remain `resolved` but unverified and the history SHALL record the failed verification attempt.
14. THE System SHALL offer read-aloud for the index and Observation list when speechSynthesis is available.

### Requirement 4: Closed-loop Actions (P0 core differentiator)

**User Story:** As a Senior or Caregiver, I want AI suggestions to become accountable human work, so that detected concerns lead to verified outcomes.

#### Acceptance Criteria

1. THE System SHALL let a user create an Action from any SafeHome Observation or high-risk Scam result by an explicit user action; AI output alone SHALL NOT create an Action.
2. THE System SHALL support the ordered status flow `detected -> confirmed -> assigned -> resolved -> verified`.
3. A user MAY transition `detected -> dismissed`; `dismissed` is terminal and SHALL retain its history.
4. THE System SHALL reject every other transition with a clear conflict error and SHALL leave state unchanged.
5. THE System SHALL require a human actor to confirm or dismiss every detected Action suggestion.
6. THE System SHALL store Action kind, title, source reference, current status, assignee, created/updated timestamps and an immutable Action history.
7. EACH history entry SHALL record previous status, new status, actor type, timestamp and an optional note.
8. WHEN a status-change request is retried with the same idempotency key, THE System SHALL return the original result without a duplicate Action or history entry.
9. ONLY a same-Room re-scan that no longer reports the linked Observation MAY perform `resolved -> verified` for a hazard Action.
10. A Caregiver MAY perform `resolved -> verified` for a Scam Action only after recording how the sender was checked through an official channel.
11. THE System SHALL keep model agents read-only with respect to Action state; application services enforce all transitions.

### Requirement 5: Care Dashboard and Action Board

**User Story:** As a Caregiver, I want to see what needs attention and what was verified, so that I can close the loop without losing the original evidence.

#### Acceptance Criteria

1. THE System SHALL show an Action Board with Pending, Resolved and Verified columns.
2. Pending SHALL include `detected`, `confirmed` and `assigned`; Resolved SHALL include `resolved`; Verified SHALL include `verified`.
3. THE System SHALL show Action title, type, assignee, age, source link and current status without relying on color alone.
4. WHEN a Caregiver opens an Action, THE System SHALL show its complete ordered history.
5. THE System SHALL provide only transitions allowed by Requirement 4 and ask for confirmation before destructive dismissal.
6. THE System SHALL retain an Alerts feed, newest first, including SOS and low-mood Alerts.
7. IF a board column or Alerts feed is empty, THEN THE System SHALL show a friendly empty state.

### Requirement 6: Honest AI states and integration

**User Story:** As a user or judge, I want to know whether a result came from live AI or demo data, so that I never mistake a fallback for a real analysis.

#### Acceptance Criteria

1. THE System SHALL route every AI call through one AI Adapter.
2. WHERE MOCK_MODE is true, THE Adapter SHALL make no AWS call and SHALL return deterministic data with Source `{ kind: "mock", label: "Demo result" }`.
3. WHERE MOCK_MODE is false, THE Adapter SHALL try Amazon Nova 2 Lite, then the configured Nova Lite model when the primary model is not enabled.
4. WHEN a live model response validates successfully, THE API SHALL return Source `{ kind: "real", label: "Live AI", model_id }`.
5. IF all live calls fail, time out or return invalid output, THEN THE Adapter SHALL return deterministic demo data with Source `{ kind: "fallback", label: "Demo result", message: "AI analysis unavailable, showing demo data" }`.
6. THE UI SHALL show the Source label beside every Scam Shield and SafeHome result and SHALL show the fallback message prominently when `kind` is `fallback`.
7. THE System SHALL never label mock or fallback content as live analysis.
8. THE health endpoint SHALL expose configured mode, last Source kind and model used without exposing credentials.
9. THE System SHALL read configuration from environment variables and SHALL NOT store secrets or full user messages in logs.

### Requirement 7: Language switch (EN/ES, P2 polish)

**User Story:** As a user, I want to use the interface in English or Spanish, so that I can understand its controls and notices.

#### Acceptance Criteria

1. THE System SHALL provide an English/Spanish switch without a page reload.
2. THE System SHALL persist the language choice and fall back to English for missing keys.
3. THE System SHALL send the chosen language to AI endpoints and provide deterministic demo responses in both languages.
4. Source labels, emergency copy, the index disclaimer and Action statuses SHALL be translated consistently.
5. Complete layout and copy polish in both languages is P2; missing-key parity remains mandatory.

### Requirement 8: Safety, ethics and accessibility

**User Story:** As a Senior or Caregiver, I want calm, accessible and bounded guidance, so that I can use the app without mistaking it for professional advice.

#### Acceptance Criteria

1. THE System SHALL show a visible notice that guidance is informational and does not replace medical, emergency or professional services on relevant screens.
2. THE System SHALL NOT give medical diagnoses, dosage advice, safety certification or guarantees that a message is legitimate.
3. THE System SHALL meet WCAG 2.1 AA contrast, offer high contrast and respect `prefers-reduced-motion`.
4. THE System SHALL support keyboard navigation, visible focus and screen-reader live regions for delivery and result states.
5. THE System SHALL NOT use color as the only signal; photo and 3D markers SHALL share numbers and accessible text.
6. Speech features SHALL be progressive enhancements and SHALL NOT be required to complete any flow.
7. Recorded audio SHALL NOT be sent to the Guardian Circle backend.

### Requirement 9: Demo data and idempotency

**User Story:** As a judge, I want a populated and repeatable public demo, so that I can assess the closed-loop workflow immediately.

#### Acceptance Criteria

1. WHEN an empty backend starts, THE System SHALL seed one demo Senior, sample Alerts, moods, Rooms, scans and Actions covering Pending, Resolved and Verified states.
2. WHEN seeded data already exists, THE System SHALL NOT duplicate it.
3. THE System SHALL provide a confirmed "Reset demo data" action that restores the same deterministic dataset.
4. THE System SHALL work without login in the MVP and SHALL show a visible Demo label.
5. Requests that create SOS Alerts, Actions or history entries SHALL accept idempotency keys and SHALL not duplicate state on retry.

### Requirement 10: Model evaluation (P1)

**User Story:** As a reviewer, I want a repeatable small evaluation, so that AI claims are supported by evidence rather than a single demo.

#### Acceptance Criteria

1. THE repository SHALL include `backend/eval/run_eval.py` and approximately 10 fictional scam examples plus 10 fictional legitimate examples.
2. IN real mode, THE script SHALL report high-risk precision, high-risk recall and valid-JSON rate without creating Actions or Alerts.
3. IN MOCK_MODE, THE script SHALL print deterministic results for every example and compute the same available metrics.
4. THE script SHALL write or update `docs/evaluation.md` with mode, model/source, dataset size, metrics, limitations and run timestamp.
5. Running real evaluation SHALL require explicit user confirmation because it invokes paid Bedrock inference.

## Out of scope

- Meds & Routine.
- Nova Sonic and server-side voice.
- Marketplace features and payments.
- Automatic emergency-service contact.
- Scam screenshot input is P2 only.
- DynamoDB, Cognito and multi-tenant care agencies are deployment extensions, not MVP requirements.
