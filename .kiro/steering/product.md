# Guardian Circle: Product

**Tagline:** Independent living, never alone.

Scope: 36-hour hackathon MVP. MOCK_MODE is the default locally; real Bedrock Nova in the cloud with MOCK fallback.

Guardian Circle is an elder-care platform built for the Kiroween 2026 hackathon (Frankenstein category). It stitches together voice, vision, 3D and AI agents into one companion for older adults and the people who care for them.

## Users

- **Older adults living alone.** Primary users of Senior Home, Scam Shield and Meds & Routine. Many have low vision, reduced dexterity or low tech confidence.
- **Family caregivers.** Use SafeHome Scan and the Care Dashboard to stay informed without hovering.
- **Care agencies.** Secondary users who monitor several people through the dashboard.

## Modules (priority order)

1. **Senior Home.** Giant buttons, a daily mood check-in and an SOS button that creates a caregiver alert. Voice assistant is a stretch goal.
2. **Scam Shield.** The user pastes an SMS or email, or describes a call. The app returns a risk level (low, medium, high), the red flags found and the recommended action.
3. **SafeHome Scan.** The user uploads a room photo. The app returns fall hazards (type, severity 1-5, position hint, fix) and a home safety score, shown in a Three.js 3D room twin with colored markers.
4. **Care Dashboard.** A simple alerts feed and mood list for caregivers.
5. **Meds & Routine (stretch).** Medication and appointment reminders, taken/missed log, adherence percentage.

## Language

The UI supports English and Spanish with a language switch. All code, comments, docs, specs and steering files are written in English.

## Ethical rule (must be visible in the app)

All advice is informational. Guardian Circle never replaces medical care or emergency services. Any screen that shows risk or health-related output must show this notice, and SOS copy must tell users to call local emergency services in a real emergency. The tone is kind, calm and never alarmist. Never give medical diagnoses or dosage advice.
