# Guardian Circle: Accessibility Rules

Target: WCAG 2.1 AA, tuned for older adults.

## Senior mode (default for Senior Home, Scam Shield, Meds)

- Body text is at least 20px. Headings are larger. Never use text below 16px anywhere.
- Touch targets are at least 64x64px with at least 12px spacing between them.
- Contrast ratio is at least 4.5:1 for text and 3:1 for UI components. Offer a high-contrast theme.
- One primary action per screen. Labels are plain words, not icons alone.
- The SOS button is always visible, has a text label, and asks for confirmation with a large "Yes, send help" and "Cancel" pair. It must be easy to cancel a mistaken press.
- No time-limited interactions and no auto-dismissing messages.
- Respect `prefers-reduced-motion`.

## Structure and assistive technology

- Semantic HTML: landmarks, one `h1` per page, labelled form controls.
- Every interactive element is keyboard reachable with a visible focus ring.
- Images have alt text. The 3D room twin has a text alternative: a list of hazards with type, severity and fix.
- Status changes (alert sent, risk result) use `aria-live` regions.
- Color is never the only signal. Hazard markers also use shape, number or label.

## Voice

- Every action must be reachable by voice when the voice feature exists (stretch goal). Until then, keep all actions simple enough to be mapped to voice commands.

## Language

- Switching between EN and ES must not change the layout or break any control. Translated strings must fit in their containers.

## Tone

- Kind, calm, short sentences. No jargon. No alarmist wording. Always show the notice that advice is informational and does not replace medical or emergency services.
