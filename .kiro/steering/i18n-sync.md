---
inclusion: manual
---

# i18n sync

Synchronize Guardian Circle's English and Spanish UI resources on demand.

1. Inspect changed frontend components and backend response messages for user-facing text or translation keys.
2. Add missing keys to both `frontend/src/i18n/en.json` and `frontend/src/i18n/es.json`, preserving the same nested key structure.
3. Keep code, comments and documentation in English; translate only UI strings and localized mock responses.
4. Do not invent uncertain translations. Mark them for human review.
5. Run the i18n key-parity test and relevant frontend tests.
6. Summarize the keys added or changed.

Invoke this workflow from Kiro chat as `/i18n-sync` or with `#i18n-sync`.
