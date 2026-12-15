# Retry log (Exercise 3, step 2)

Run: DOC-001..DOC-015 with validation + retry. `validate.py` passed all 15 on the
first attempt, so no retry fired. Scoring against `labels.json` still found 6 wrong
fields in 5 documents: all well-formed but wrong, which the validator cannot see.

## Which errors a retry can fix (TS 4.4 K2, S1, S2)

| Error | Retry fixes it? | Why |
|---|---|---|
| Date not in YYYY-MM-DD | Yes, as a safety net | Validator detects it and the document has the date. Main fix is prevention: a normalisation rule in the prompt (TS 4.3 S6). |
| Line items copied wrong (sum != calculated_total, wrong conflict_detected) | Usually | Validator detects it and the numbers are in the document. |
| Genuine total conflict in the source (e.g. DOC-004: 337.50 vs 322.50) | No, and it shouldn't | Not an extraction error: the right output is conflict_detected = true. Route to a human. |
| Invented PO (e.g. `<UNKNOWN>` when null was forbidden) | Yes | Validator sees the string isn't in the document; the retry returns null. Prevention: nullable po_number (TS 4.3 S4). |
| PO only "in the master agreement" (DOC-006) | No | The number is in a document we don't have. A retry can't add missing information. Output null. |
| DD/MM read as MM/DD (DOC-008, 011, 014) | No | Validator can't see it, so a retry never starts. Fix: detect the format from cues (day > 12, layout convention) plus few-shot examples; if still ambiguous, human review. |
| Clear terms mapped to `other` ("within 30 days" → net_30; DOC-002, 013, 014) | No | Same: valid enum value, invisible to the validator. Fix: few-shot examples. |

## Policy

- Up to 3 retries with the document, the failed extraction and the exact errors.
- Still failing after 3 → `needs_review: true`, routed to a human.
- Genuine conflicts and ambiguous dates also go to a human, not to retries.

## Observed retry (step 3 run)

- DOC-001: first attempt gave `calculated_total` 765.0 instead of the line sum 764.90.
  Validator caught it, retry 1 fixed it. Confirms: arithmetic slips are fixable by
  retry with the specific error, because the numbers are in the document.
  The document's own conflict (stated 785.40) correctly stayed `conflict_detected: true`
  and was routed to a human.

## Batch run (step 4)

- 100 docs in one batch (`msgbatch_0148ug1s5BDDvoQZLoGYeSVB`): 100 succeeded, 0 errored.
- DOC-100 (~1.4 MB) did **not** fail: Haiku 5.5 has a 1M-token context, so it fit.
  The lab expected a context-limit failure; on the exam the answer is still
  "resubmit only that doc, chunked" (TS 4.5 S3).
- DOC-038 succeeded but failed validation: quantity read as 1 instead of 2
  ("2 Monitor arm @79.90 159.80"). Resubmitted **only** DOC-038, by `custom_id`,
  with its validation error added to the request (`batch.py resubmit`, TS 4.5 S3, K4).

## SLA worksheet (learner's answers)

| Question | Answer | Guide |
|---|---|---|
| Docs arrive all day, finance needs each within 30 h, a batch can take 24 h. How often to submit? | 30 − 24 = 6 h of slack at most. Submit **every 4 h**: the remaining ~2 h are a buffer to handle failures (resubmit or fix by hand) and still meet 30 h. | TS 4.5 S2 uses exactly 4-hour windows |
| Batch API for a pre-merge check? | No. The developer is blocked waiting for the result; batch has no latency guarantee. Use the synchronous API. | TS 4.5 K2, S1 |
| Multi-turn tool calling inside one batch request? | No. A batch request can't execute tools mid-request and continue. | TS 4.5 K3 |
- DOC-038 resubmission 1: quantity fixed (2), but `calculated_total` came back 236.8
  (lines sum to 235.80) and `conflict_detected` flipped to true. Resubmission 2:
  passed validation. Two retries, within the 3-retry policy.

## Human review routing (step 5, learner's decision)

Calibration run: no rules/examples (`NO_FEW_SHOT=1`), 100 docs, `field_confidence` per field.
Overall 97.6%, but receipt × invoice_date was 55% (TS 5.5 K1): 15 of the 18 receipts whose
day is ≤ 12 were read as MM/DD. Payment terms mapped to `other` 9 times, 6 of them at
confidence 0.9: confident and wrong, so a confidence threshold can't catch them.
With the production prompt (rules + examples) both cells are 100% on all 100 docs.

| Rule | Why |
|---|---|
| No confidence threshold | Confidence isn't monotonic (0.5–0.6 band 100% correct, 0.7–0.8 band 70%) and misses the confident `other` errors (TS 5.5 S3) |
| Receipt dates: no human review | The day-first rule took the cell from 55% to 100%; checked per layout and field before removing review (TS 5.5 S2, K4) |
| `payment_terms == other` → always a human | Every terms error was `other`; it occurred 0 times in the production run, so it costs almost no reviewer time (TS 5.5 S4) |
| ~5% random spot check of clean docs | 100% on 100 docs doesn't cover new vendors or formats; ongoing sampling catches new error patterns (TS 5.5 S1, K2) |
| Conflicts, PO in another document, validation failing after 3 retries → human | From steps 1–3 |
