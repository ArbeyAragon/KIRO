# Guardian Circle: Product

**Positioning:** Guardian Circle: AI-powered, human-centered, closed-loop protection for independent living. Make the invisible visible.

**Tagline:** Independent living, never alone.

Scope: 36-hour hackathon MVP. MOCK_MODE is the default locally; real Bedrock Nova in the cloud with MOCK fallback.

Guardian Circle is an elder-care platform built for the Kiroween 2026 hackathon (Frankenstein category). It combines voice, vision, an approximate 3D room layout and AI agents, then turns observations into human-confirmed Actions that can be resolved and verified.

## Users

- **Older adults living alone.** Primary users of Senior Home, SOS and Scam Shield. Many have low vision, reduced dexterity or low tech confidence.
- **Family caregivers (the Care Circle).** Confirm or dismiss AI suggestions, take ownership of Actions and verify outcomes without hovering.
- **Care agencies.** Secondary users who may monitor several people through the action board.

## Product principles

1. **Make the invisible visible.** Explain suspicious messages and room observations in plain language, with numbered visual evidence.
2. **Close the loop.** A finding is useful only when a person can confirm it, assign it, resolve it and verify the outcome.
3. **Humans remain in control.** AI produces suggestions. A Senior or Caregiver decides whether an Action is created or dismissed.
4. **Be honest about AI.** Mock and fallback outputs are always labelled "Demo result". If live analysis fails, the app says so explicitly.
5. **Never overclaim.** The app does not certify a home as safe, calculate a fall probability, guarantee that a message is legitimate or replace emergency, medical or professional advice.

## Modules (priority order)

1. **Senior Home and SOS.** Giant controls, honest SOS delivery status and a minimal mood check-in.
2. **Scam Shield.** Combines deterministic warning-sign rules with a Nova explanation. A high-risk result can become an Action only after the user presses "Ask my family for help".
3. **SafeHome Scan.** Finds room observations with normalized bounding boxes, overlays numbered markers on the photo, and maps them into an **approximate room layout**. Each observation can become a closed-loop Action.
4. **Care Dashboard / Action Board.** Pending, resolved and verified Actions with immutable history, plus an alerts feed.
5. **Re-scan verification.** A resolved room Action becomes verified only when a later scan of the same room no longer reports the observation.

## Language

The UI supports English and Spanish with a language switch. All code, comments, docs, specs and steering files are written in English. Complete EN/ES polish is P2; the P0 demo must remain understandable in English.

## Scope boundaries

- Mood check-in, browser read-aloud and dictation are minimal P1 support features.
- Meds & Routine, Nova Sonic, marketplace features and payments are out of scope.
- Scam screenshot input through Nova vision is P2.

## Ethical rule (must be visible in the app)

All advice is informational. Guardian Circle never replaces medical care or emergency services. Any screen that shows risk, an observation, mood output or an Open observations index must show this notice. SOS must show the Australian emergency number `000` when delivery is not confirmed. The tone is kind, calm and never alarmist. Never give medical diagnoses or dosage advice.
