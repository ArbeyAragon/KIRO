# Guardian Circle API

The FastAPI service uses same-origin paths in production. Interactive OpenAPI documentation is available at `/docs`; the schema is `/openapi.json`.

## Conventions

- JSON unless an endpoint says `multipart/form-data` or image.
- Datetimes are UTC ISO-8601.
- IDs for Rooms, Scans, Observations, ScamChecks, and Actions are UUIDs.
- Mutation errors use:

```json
{"error":{"code":"bad_request","message":"Human-readable message"}}
```

Mapped codes are `bad_request` (400), `not_found` (404), `conflict` (409), `file_too_large` (413), `unsupported_media_type` (415), and `validation_error` (422).

`POST /api/sos`, `POST /api/actions`, and Action transitions require exactly one header:

```http
Idempotency-Key: at-least-8-safe-characters
```

Keys are 8–128 characters using letters, numbers, `.`, `_`, `:`, or `-`. Retrying the same endpoint/key returns the original mutation response without a duplicate.

## Shared Source object

```json
{
  "kind": "mock",
  "label": "Demo result",
  "message": null,
  "model_id": null
}
```

`kind` is `mock`, `real`, or `fallback`. A fallback uses label `Demo result` and message `AI analysis unavailable, showing demo data`.

---

## Health

### `GET /health`

No request body.

Response:

```json
{"status":"ok","mode":"mock","last_source":"mock"}
```

`mode` is configuration, not proof of a successful live-model call.

---

## Senior, Alerts, Moods, and reset

### `GET /api/senior`

Response:

```json
{
  "id":"demo-senior",
  "name":"Margaret",
  "created_at":"2026-12-03T08:00:00Z",
  "demo":true
}
```

Returns 404 if no Senior exists.

### `GET /api/alerts`

Response, newest first (maximum 50):

```json
[
  {
    "id":5,
    "senior_id":"demo-senior",
    "type":"unsafe_home",
    "message":"A recent room scan needs review.",
    "status":"new",
    "created_at":"2026-12-03T05:00:00Z",
    "is_seed":true,
    "idempotency_key":null
  }
]
```

Alert types are `sos`, `low_mood`, `scam_high`, and `unsafe_home`. No acknowledgement endpoint is currently implemented.

### `GET /api/moods`

Response, newest first (maximum 14):

```json
[
  {
    "id":7,
    "senior_id":"demo-senior",
    "value":4,
    "created_at":"2026-12-03T08:00:00Z",
    "is_seed":true
  }
]
```

The current UI has no mood-write flow.

### `POST /api/demo/reset`

No request body.

Response:

```json
{"ok":true}
```

Deletes current local data and restores the deterministic seed. This public demo endpoint has no authentication.

---

## SOS

### `POST /api/sos`

Header:

```http
Idempotency-Key: sos-confirmation-001
```

No body.

Response:

```json
{
  "alert":{
    "id":6,
    "senior_id":"demo-senior",
    "type":"sos",
    "message":"Margaret sent an SOS alert.",
    "status":"new",
    "created_at":"2026-12-03T09:00:00Z",
    "is_seed":false,
    "idempotency_key":"sos-confirmation-001"
  },
  "delivery":"persisted"
}
```

`persisted` means the Alert is stored in Guardian Circle’s dashboard. It does not mean SMS, push, email, or emergency-service delivery.

---

## Scam Shield

### `POST /api/scam/check`

Request:

```json
{
  "text":"URGENT: send your verification code at https://example.invalid",
  "lang":"en"
}
```

`text` is trimmed and must contain 1–5,000 characters. `lang` is `en` or `es` and defaults to `en`. Extra fields are rejected.

Response:

```json
{
  "id":"11111111-1111-4111-8111-111111111111",
  "risk":"high",
  "rule_hits":["credential_request","urgent_pressure","external_link"],
  "summary":"Strong warning signs found. Do not reply or pay.",
  "warning_signs":[
    "It asks for a password, PIN or security code.",
    "It pressures you to act urgently.",
    "It includes a link that should be checked independently."
  ],
  "recommended_action":"Stop, share no details, and ask your family for help.",
  "source":{"kind":"mock","label":"Demo result","message":null,"model_id":null}
}
```

Risk is `low`, `medium`, or `high`. Analysis alone creates no Alert or Action.

---

## Actions

Action shape:

```json
{
  "id":"11111111-1111-4111-8111-111111111111",
  "senior_id":"demo-senior",
  "kind":"hazard",
  "source_type":"observation",
  "source_id":"22222222-2222-4222-8222-222222222222",
  "title":"Review the loose rug",
  "status":"detected",
  "assignee":null,
  "created_at":"2026-12-03T09:00:00Z",
  "updated_at":"2026-12-03T09:00:00Z"
}
```

Statuses are `detected`, `confirmed`, `assigned`, `resolved`, `verified`, and `dismissed`.

### `POST /api/actions`

Header:

```http
Idempotency-Key: create-action-001
```

Request:

```json
{
  "source_type":"scam_check",
  "source_id":"11111111-1111-4111-8111-111111111111",
  "title":"Ask family to review this message",
  "actor_type":"senior"
}
```

`source_type` is `observation`, `scam_check`, or a closed `demo` source. Observation sources become hazard Actions; only persisted high-risk ScamChecks become scam Actions. `actor_type` must be `senior` or `caregiver`.

Response: the new Action in `detected` state. Invalid/missing sources return 404; domain conflicts return 409.

### `GET /api/actions`

Optional filters:

```text
/api/actions?status=detected&kind=hazard
```

Response: Action array, newest first (maximum 100).

```json
[
  {
    "id":"00000000-0000-4000-8000-000000000001",
    "senior_id":"demo-senior",
    "kind":"hazard",
    "source_type":"demo",
    "source_id":"demo-observation-loose-rug",
    "title":"Review the loose living-room rug",
    "status":"detected",
    "assignee":null,
    "created_at":"2026-12-02T22:00:00Z",
    "updated_at":"2026-12-02T22:00:00Z"
  }
]
```

### `GET /api/actions/{action_id}`

Response: Action plus immutable history, oldest first.

```json
{
  "id":"00000000-0000-4000-8000-000000000001",
  "senior_id":"demo-senior",
  "kind":"hazard",
  "source_type":"demo",
  "source_id":"demo-observation-loose-rug",
  "title":"Review the loose living-room rug",
  "status":"detected",
  "assignee":null,
  "created_at":"2026-12-02T22:00:00Z",
  "updated_at":"2026-12-02T22:00:00Z",
  "history":[
    {
      "id":1,
      "action_id":"00000000-0000-4000-8000-000000000001",
      "event":"created",
      "from_status":null,
      "to_status":"detected",
      "actor_type":"senior",
      "note":null,
      "evidence_scan_id":null,
      "created_at":"2026-12-02T22:00:00Z"
    }
  ]
}
```

Unknown Actions return 404; malformed UUIDs return 422.

### `POST /api/actions/{action_id}/transition`

Header:

```http
Idempotency-Key: assign-action-001
```

Assignment request:

```json
{
  "to_status":"assigned",
  "actor_type":"caregiver",
  "assignee":"Alex",
  "note":"Assigned to Alex."
}
```

Response: updated Action.

Allowed flow:

```text
detected -> confirmed -> assigned -> resolved -> verified
        \-> dismissed
```

Human actors perform confirmation, dismissal, assignment, and resolution. Assignment requires `assignee`. Scam verification requires Caregiver actor and an official-channel note. Hazard verification is rejected here and can occur only through same-Room re-scan evidence. Invalid transitions return 409.

---

## Rooms and SafeHome Scan

### `POST /api/rooms`

Request:

```json
{"name":"Bedroom"}
```

Response:

```json
{
  "id":"11111111-1111-4111-8111-111111111111",
  "senior_id":"demo-senior",
  "name":"Bedroom",
  "created_at":"2026-12-03T09:00:00Z",
  "is_seed":false
}
```

Name is trimmed, 1–100 characters.

### `GET /api/rooms`

Response, oldest first:

```json
[
  {
    "id":"00000000-0000-4000-8000-000000000101",
    "senior_id":"demo-senior",
    "name":"Living room",
    "created_at":"2026-11-25T08:00:00Z",
    "is_seed":true
  }
]
```

### `GET /api/scan/samples`

Response:

```json
[
  {
    "id":"room_cluttered",
    "name":"Cluttered",
    "image_url":"/api/scan/samples/room_cluttered/image"
  },
  {
    "id":"room_safe",
    "name":"Safe",
    "image_url":"/api/scan/samples/room_safe/image"
  }
]
```

### `GET /api/scan/samples/{sample_id}/image`

Returns `image/jpeg` for the photorealistic (AI-generated) `room_cluttered` or `room_safe` demo. Unknown sample: 404.

### `POST /api/rooms/{room_id}/scans`

Content type: `multipart/form-data`.

Provide exactly one:

- `file`: valid JPEG/PNG, maximum 5 MiB; or
- `sample_id`: `room_cluttered` or `room_safe`.

Optional fields:

- `lang`: `en` or `es`, default `en`.
- `previous_scan_id`: UUID of a Scan in the same Room.

Example sample request:

```bash
curl -X POST \
  -F sample_id=room_cluttered \
  -F lang=en \
  http://localhost:8000/api/rooms/<ROOM_ID>/scans
```

Response:

```json
{
  "id":"11111111-1111-4111-8111-111111111111",
  "room_id":"00000000-0000-4000-8000-000000000101",
  "previous_scan_id":null,
  "image_path":"mock://room_cluttered",
  "open_observations_index":51,
  "source":{"kind":"mock","label":"Demo result","message":null,"model_id":null},
  "created_at":"2026-12-03T09:00:00Z",
  "observations":[
    {
      "id":"22222222-2222-4222-8222-222222222222",
      "scan_id":"11111111-1111-4111-8111-111111111111",
      "type":"loose_rug",
      "severity":4,
      "position":"floor_center",
      "bbox":{"x1":170,"y1":620,"x2":610,"y2":900},
      "fix":"Secure or remove the loose rug.",
      "fingerprint":"sha256-hex-value"
    }
  ],
  "verification_outcomes":[]
}
```

Outcomes are `verified`, `still_present`, or `skipped_fallback`. Both/neither image inputs return 400; bad Room/sample 404; oversize 413; invalid MIME/magic 415; malformed enums/UUIDs 422.

### `GET /api/rooms/{room_id}/scans`

Response: Scan summaries without Observations, newest first.

```json
[
  {
    "id":"11111111-1111-4111-8111-111111111111",
    "room_id":"00000000-0000-4000-8000-000000000101",
    "previous_scan_id":null,
    "image_path":"mock://room_safe",
    "open_observations_index":2,
    "source":{"kind":"mock","label":"Demo result","message":null,"model_id":null},
    "created_at":"2026-12-03T09:00:00Z"
  }
]
```

Unknown Room: 404.

### `GET /api/scans/{scan_id}`

Response: persisted ScanDetail with Observations. `verification_outcomes` are generated during scan creation and are not persisted, so a later GET normally returns an empty outcome list.

Unknown Scan: 404.

### `GET /api/scans/{scan_id}/image`

Returns the persisted `image/jpeg` or `image/png`. Mock scans resolve to the bundled demo JPGs. Missing Scan or file: 404.

---

## Framework endpoints

| Method | Path | Response |
|---|---|---|
| GET | `/openapi.json` | OpenAPI JSON. |
| GET | `/docs` | Swagger UI HTML. |
| GET | `/docs/oauth2-redirect` | Swagger OAuth redirect HTML. |
| GET | `/redoc` | ReDoc HTML. |

No endpoint currently requires authentication. Do not send real personal, medical, financial, or home data to the public demo.
