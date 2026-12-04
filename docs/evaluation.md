# Scam Shield Evaluation

> **Real evaluation pending (Task 15.1).** No paid Bedrock evaluation has been run, and this document does not claim model precision or recall.

## Planned evaluation

Task 15.1 will add `backend/eval/run_eval.py` and approximately 20 fictional messages:

- about 10 labelled scam examples; and
- about 10 labelled legitimate examples.

The dataset will cover credential/code requests, bank-detail requests, gift cards, cryptocurrency, urgent pressure, external links, family-emergency impersonation, and ordinary appointment, delivery, and family messages.

## Metrics

The script will report:

| Metric | Definition |
|---|---|
| High-risk precision | Of messages classified `high`, the fraction labelled scam. |
| High-risk recall | Of messages labelled scam, the fraction classified `high`. |
| Valid-JSON rate | Fraction of live responses that parse and pass the strict Scam result schema. |
| Source counts | Number of `real`, `mock`, and `fallback` results. |

It will also print each fictional case ID, expected label, returned risk, deterministic rule hits, Source, and schema validity.

## Modes

- **MOCK_MODE:** deterministic rules/results; no AWS request. The planned script will print cases and compute available metrics.
- **Real mode:** Nova 2 Lite with the planned Nova Lite fallback. Running it will incur AWS inference cost and therefore requires explicit approval first.

## Safety and limitations

- No real messages, credentials, names, phone numbers, or financial details will be included.
- Deterministic rules set a minimum risk and cannot be lowered by model output.
- A low result means only: “No strong warning signs found. Verify through an official channel.”
- The evaluation will be a small hackathon diagnostic, not evidence of production safety, fairness, or fraud-detection accuracy.
- Invalid output must produce visibly labelled fallback demo data, never an unlabelled live low-risk result.
