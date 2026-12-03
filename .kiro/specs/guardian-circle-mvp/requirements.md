# Requirements Document: Guardian Circle MVP

## Introduction

Guardian Circle ("Independent living, never alone") is an elder-care web app built for the Kiroween 2026 hackathon (Frankenstein category). It combines a senior-friendly home screen, scam detection, home hazard analysis with a 3D room twin, and a caregiver dashboard.

Scope: 36-hour hackathon MVP. MOCK_MODE is the default locally; real Bedrock Nova in the cloud with MOCK fallback.

Priority order: (1) Senior Home, (2) Scam Shield, (3) SafeHome Scan, (4) Care Dashboard, (5) EN/ES switch, (6) MOCK_MODE, (7) demo data. Stretch goals are listed at the end and are out of scope for the MVP.

## Glossary

- **System**: the Guardian Circle application (frontend and backend together).
- **Senior**: an older adult using the app.
- **Caregiver**: a family member or agency staff member who monitors a Senior.
- **Alert**: a record created for a Caregiver, for example an SOS.
- **Hazard**: a fall risk found in a room photo.
- **Safety Score**: an integer from 0 to 100 summarizing the hazards of a room (100 is safest).
- **AI Adapter**: the single backend component through which every AI call passes.
- **MOCK_MODE**: an environment flag that makes the AI Adapter return deterministic fake data.

## Requirements

### Requirement 1: Senior Home

**User Story:** As a Senior, I want large, simple controls, so that I can ask for help or tell my family how I feel without difficulty.

#### Acceptance Criteria

1. THE System SHALL show a Senior Home screen with body text of at least 20px and interactive targets of at least 64x64px.
2. THE System SHALL show an SOS button on every Senior screen, with a visible text label.
3. WHEN a Senior presses the SOS button, THE System SHALL ask for confirmation using a "Yes, send help" button and a "Cancel" button.
4. WHEN a Senior confirms the SOS, THE System SHALL create an Alert of type "sos" with a timestamp and show a confirmation message.
5. WHEN a Senior cancels the SOS confirmation, THE System SHALL create no Alert and return to the previous screen.
6. THE System SHALL show a notice that SOS in Guardian Circle does not replace local emergency services, with advice to call them in a real emergency.
7. THE System SHALL offer a daily mood check-in with five options, each with a text label (for example "Very good" to "Very low").
8. WHEN a Senior submits a mood check-in, THE System SHALL store the mood with a timestamp and show a kind acknowledgement.
9. IF a mood check-in has the lowest value, THEN THE System SHALL create an Alert of type "low_mood" for Caregivers.
10. THE System SHALL show a "Read aloud" button on Senior Home that reads the main text of the screen using the browser Web Speech API (speechSynthesis), in the current UI language.
11. WHEN a Senior presses "Read aloud" while speech is playing, THE System SHALL stop the speech.
12. IF the browser does not support speechSynthesis, THEN THE System SHALL hide the "Read aloud" buttons without showing an error.

### Requirement 2: Scam Shield

**User Story:** As a Senior, I want to check a suspicious message, so that I know whether it is a scam and what to do.

#### Acceptance Criteria

1. THE System SHALL provide a text input where a user can paste an SMS, an email or a description of a phone call.
2. WHEN a user submits text, THE System SHALL return a risk level that is exactly one of "low", "medium" or "high".
3. WHEN the risk level is "medium" or "high", THE System SHALL return at least one red flag explaining the risk in plain language.
4. THE System SHALL return one recommended action for every result.
5. IF the submitted text is empty or longer than 5,000 characters, THEN THE System SHALL reject it with a clear error message and no AI call.
6. WHEN the risk level is "high", THE System SHALL offer a button to notify a Caregiver, which creates an Alert of type "scam_high".
7. THE System SHALL show the notice that results are informational and not a guarantee.
8. THE System SHALL show a "Read aloud" button on the Scam Shield result that reads the risk level, red flags and recommended action using speechSynthesis.
9. WHERE the browser supports SpeechRecognition, THE System SHALL show a dictation button that fills the Scam Shield text box with the recognized speech in the current UI language.
10. IF the browser does not support SpeechRecognition, THEN THE System SHALL hide the dictation button without showing an error.
11. IF microphone permission is denied or recognition fails, THEN THE System SHALL show a short, kind message and keep the text box usable by keyboard.

### Requirement 3: SafeHome Scan

**User Story:** As a family member, I want to scan a room photo for fall hazards, so that I can fix them before an accident.

#### Acceptance Criteria

1. THE System SHALL let a user upload one room photo in JPEG or PNG format, up to 5 MB.
2. IF the file type or size is invalid, THEN THE System SHALL reject it with a clear error message and make no AI call.
3. WHEN a valid photo is uploaded, THE System SHALL return a list of Hazards, each with a type, a severity from 1 to 5, a position hint and a recommended fix.
4. WHEN Hazards are returned, THE System SHALL compute a Safety Score from 0 to 100 that does not increase when a Hazard is added or when a Hazard severity increases.
5. THE System SHALL render a 3D room twin with one colored marker per Hazard, placed using the position hint.
6. THE System SHALL show each marker with a number or label in addition to its color.
7. THE System SHALL provide a text list of all Hazards as an alternative to the 3D view.
8. WHERE MOCK_MODE is on, THE System SHALL offer at least two sample room images that return deterministic Hazards.
9. WHEN a Safety Score is below 50, THE System SHALL create an Alert of type "unsafe_home".
10. THE System SHALL show a "Read aloud" button on the SafeHome Scan result that reads the Safety Score and the Hazard list using speechSynthesis.

### Requirement 4: Care Dashboard

**User Story:** As a Caregiver, I want to see recent alerts and moods, so that I know how the Senior is doing.

#### Acceptance Criteria

1. THE System SHALL show a feed of Alerts, newest first, with type, timestamp and status.
2. WHEN a new Alert is created, THE System SHALL show it in the feed on the next load or refresh of the dashboard.
3. THE System SHALL show a list of recent mood check-ins with date and label.
4. WHEN a Caregiver marks an Alert as acknowledged, THE System SHALL store the status change.
5. IF there are no Alerts or moods, THEN THE System SHALL show a friendly empty-state message.

### Requirement 5: Language switch (EN/ES)

**User Story:** As a user, I want to use the app in English or Spanish, so that I can understand every screen.

#### Acceptance Criteria

1. THE System SHALL provide a language switch for English and Spanish on every screen.
2. WHEN the user switches the language, THE System SHALL translate all UI text without a page reload and without breaking the layout.
3. THE System SHALL remember the chosen language between visits.
4. WHEN the language is Spanish, THE System SHALL request AI responses (Scam Shield and SafeHome Scan) in Spanish, and MOCK_MODE data SHALL exist in both languages.
5. IF a translation key is missing, THEN THE System SHALL fall back to English.

### Requirement 6: MOCK_MODE and AI integration

**User Story:** As a developer or judge, I want the app to work without cloud credentials, so that it can be tried anywhere.

#### Acceptance Criteria

1. THE System SHALL route every AI call through a single AI Adapter.
2. WHERE the MOCK_MODE flag is true, THE AI Adapter SHALL return deterministic data with the same schema as real responses and SHALL make no network call to AWS.
3. THE System SHALL default MOCK_MODE to true when running locally.
4. WHERE MOCK_MODE is false, THE AI Adapter SHALL call Amazon Bedrock with Amazon Nova Lite.
5. IF a Bedrock call fails or returns output that does not match the schema, THEN THE AI Adapter SHALL fall back to the MOCK_MODE response and record that a fallback happened.
6. THE System SHALL expose the current mode (mock, real or fallback) in the health endpoint and in a small visible indicator in the UI.
7. THE System SHALL read configuration from environment variables and SHALL NOT store secrets in code or logs.

### Requirement 7: Safety, ethics and accessibility

**User Story:** As a Senior or Caregiver, I want clear, kind and safe guidance, so that I can trust the app without mistaking it for medical care.

#### Acceptance Criteria

1. THE System SHALL show a visible notice that advice is informational and does not replace medical or emergency services on every screen that shows risk, hazard or mood output.
2. THE System SHALL NOT give medical diagnoses or medication dosage advice.
3. THE System SHALL meet WCAG 2.1 AA contrast and offer a high-contrast theme.
4. THE System SHALL support keyboard navigation with a visible focus indicator on every interactive element.
5. THE System SHALL announce status changes (Alert sent, result ready) to screen readers using live regions.
6. THE System SHALL NOT use color as the only way to convey meaning.
7. THE System SHALL offer "Read aloud" on Senior Home, Scam Shield results and SafeHome Scan results, and voice dictation in the Scam Shield text box, as described in Requirements 1, 2 and 3.
8. THE System SHALL treat speech features as progressive enhancements: every feature SHALL remain fully usable by keyboard and touch when speech is unavailable.
9. THE System SHALL NOT send recorded audio to any server; speech recognition and synthesis SHALL use only browser capabilities.

### Requirement 8: Demo data

**User Story:** As a judge, I want to open the public deployment and immediately see a populated app without logging in, so that I can evaluate it quickly.

#### Acceptance Criteria

1. WHEN the backend starts and the data store has no Senior, THE System SHALL seed one demo Senior with sample Alerts (of several types and statuses) and sample mood check-ins covering the previous 7 days.
2. WHEN the backend starts and demo data already exists, THE System SHALL NOT duplicate it.
3. THE System SHALL provide a "Reset demo data" action that deletes user-created records and restores the seeded data.
4. WHEN the user triggers "Reset demo data", THE System SHALL ask for confirmation first and show a confirmation message afterwards.
5. THE System SHALL work without login in the MVP and SHALL show a visible "Demo" label so users know the data is sample data.
6. THE System SHALL make seeded data deterministic so that screenshots and tests are reproducible.

## Stretch goals (out of MVP scope)

- Meds & Routine: reminders, taken/missed log, adherence percentage.
- Nova Sonic voice assistant and full voice commands (browser read-aloud and dictation are in the MVP).
- DynamoDB repository implementation.
- Authentication with Cognito.
