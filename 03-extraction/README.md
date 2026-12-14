# Exercise 3: Structured data extraction pipeline

**Guide section 8, Exercise 3.** Domains 4 and 5. Exam Scenario 6
("Structured Data Extraction") is this system.

**Time:** core (steps 0–3) ≈ 2–2.5 h · steps 4–5 ≈ 1–1.5 h (do them on Day 14 if Day 9 runs long)
**Uses your API key:** yes. A small model keeps the whole exercise to about
a dollar. `docs/DOC-100.txt` is deliberately huge (~1.4 MB) for the batch
failure step; it's the only expensive document, and it's sent only in
step 4.

## The corpus

`docs/` holds 100 vendor documents in three layouts: formal **table**
invoices, chatty **email** invoices, and terse **receipts**. `labels.json`
has the correct answers. **Don't show `labels.json` to the model.** It's
for scoring only.

Built-in difficulties:
- About 30% have **no PO number**. A few say the PO is "in the master
  agreement", which you don't have.
- About 17% have a stated total that **doesn't match** the line items.
- About 15% have **vague payment terms** ("whenever is convenient").
- Email invoices write dates like "November 3rd, 2026".

## Output contract

Whatever schema you design, each extraction must be saved as
`extractions/<doc_id>.json` with these fields (the scripts rely on the
names):

`doc_id, document_type, vendor_name, invoice_number, po_number,
invoice_date (YYYY-MM-DD), currency, line_items[{description, quantity,
unit_price, amount}], stated_total, calculated_total, conflict_detected,
payment_terms (net_15 | net_30 | net_60 | due_on_receipt | unclear | other),
payment_terms_detail`

## Step 0: Setup (10 min)

```bash
cd exercises/03-extraction
python3 -m venv .venv && source .venv/bin/activate     # Windows: .venv\Scripts\activate
pip install anthropic pydantic
claude
```

Read one document of each layout (DOC-001 email, DOC-002 receipt, DOC-003
table).

## Step 1: Design the schema and extract one document (40 min) · TS 4.3

🧭 **YOU DECIDE** the JSON schema, in `schema.json`:
- Which fields are **required**, and which are **nullable** because the
  source might not contain them (S4)? What happens to `po_number` if you
  make it required?
- `payment_terms`: an enum with `"unclear"` for vague wording, and
  `"other"` + `payment_terms_detail` for anything new (S5).
- `document_type`: what's the extensible pattern?

Then ask Claude to build `extract.py DOC-001`, which defines an extraction
**tool** whose `input_schema` is your schema, forces it with `tool_choice`
(S1, S3), and saves the tool_use input as `extractions/DOC-001.json`.

Run it on a document with no PO (`DOC-004`), then on one whose PO is in a
document you don't have (`DOC-006`, "see attached master agreement"). Then
temporarily make `po_number` required and run it again. What does the
model do now?

## Step 2: Validation and retry (35 min) · TS 4.4

```bash
python3 tools/validate.py extractions/
```

The schema guarantees **shape**. `validate.py` catches **meaning**:
arithmetic, fabricated POs, date formats, and `conflict_detected` vs the
two totals (TS 4.3 K3; TS 4.4 S4).

Ask Claude to add a retry to `extract.py`: when validation fails, send a
follow-up with **the original document, the failed extraction, and the
specific errors** (TS 4.4 S1), at most twice.

🧭 **YOU DECIDE / record:** in `retry-log.md`, list which errors the retry
fixed (format, arithmetic) and which it couldn't, and why (TS 4.4 K2, S2).

## Step 3: Few-shot for varied layouts (40 min) · TS 4.2, 4.3 S6

1. Extract DOC-001 to DOC-015 (5 of each layout) and run
   `python3 tools/score.py`. Look at the layout columns, not the overall
   number.
2. Add **one short example per layout** to the prompt, showing correct
   extraction from that format (TS 4.2 S4, S5), plus a **normalisation
   rule** for dates (TS 4.3 S6).
3. Re-run and re-score. Which layout/field cell moved the most?

## Step 4: Batch it (45 min) · TS 4.5

1. Prompt refinement on a sample comes **first**. You just did it in step
   3 (TS 4.5 S4).
2. Ask Claude to write `batch.py`: submit all 100 documents to the
   **Message Batches API** with `custom_id` = doc_id, poll until done,
   save the results, and list failed custom_ids (TS 4.5 K4).
3. Find what failed (expect DOC-100: why?). Resubmit **only** the failures,
   modified: chunk DOC-100 and extract from the chunk that holds the
   invoice (TS 4.5 S3).
4. 🧭 **SLA worksheet** (write it in `retry-log.md`): documents arrive all
   day; finance needs each extraction within 30 hours; a batch can take up
   to 24 hours. How often must you submit? Compare your answer with
   TS 4.5 S2. Then: could the batch API run a **pre-merge** check? (K2,
   S1.) Could it run a multi-turn **tool-calling** loop inside one request?
   (K3.)

## Step 5: Human review routing (30 min) · TS 5.5, 4.6 S3

1. Have the model also output `field_confidence` (0–1 per field).
2. `python3 tools/score.py --sample 5` shows accuracy **by layout and
   field** (an overall 97% can hide a 50% cell, TS 5.5 K1) and **accuracy
   per confidence band**, measured against the labels.
3. 🧭 **YOU DECIDE** a review threshold using the calibration table, not
   the raw confidence. Which fields or layouts would you still route to a
   human regardless (TS 5.5 S2, S4)? What does the stratified sample of
   *high-confidence* fields find (S1)?

---

## Done when

- [ ] Missing POs come back `null`, never invented
- [ ] `retry-log.md` separates fixable from unfixable errors, with reasons
- [ ] You can show a layout/field cell that few-shot examples improved
- [ ] Batch submitted, failures found by `custom_id`, only those resubmitted
- [ ] A review threshold chosen from calibration data, with your reasoning
