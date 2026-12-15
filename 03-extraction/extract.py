"""Exercise 3: extract one or more documents into extractions/<doc_id>.json (TS 4.3).

Run:  .venv/bin/python extract.py DOC-001 [DOC-004 ...]     (needs ANTHROPIC_API_KEY)
"""
import json
import os
import random
import sys
from pathlib import Path

import anthropic

HERE = Path(__file__).parent
MODEL = "claude-haiku-5-5"   # small model; accepts a forced tool_choice
SCHEMA = json.loads((HERE / "schema.json").read_text())

# Step 1 experiment: PO_REQUIRED=1 forbids null in po_number, to see whether the model invents one.
PO_REQUIRED = os.environ.get("PO_REQUIRED") == "1"
if PO_REQUIRED:
    SCHEMA["properties"]["po_number"] = {"type": "string", "description": "Purchase order number."}

TOOL = {
    "name": "extract_invoice",
    "description": "Record the data extracted from one vendor document.",
    "input_schema": SCHEMA,          # your schema is the tool's input (TS 4.3 S1)
}

SPOT_CHECK_RATE = 0.05   # learner decision: about 1 in 20 clean documents
FEW_SHOT = os.environ.get("NO_FEW_SHOT") != "1"   # NO_FEW_SHOT=1 reproduces the step-2 baseline
# Step 5: OUT_DIR=<folder> writes somewhere else, so a calibration run doesn't overwrite extractions/.

RULES = """
Normalisation rules (TS 4.3 S6):
- invoice_date is always YYYY-MM-DD.
  - Receipts write dates as DD/MM/YY (day first): 05/10/26 is 2026-10-05, never 2026-05-10.
  - Emails write dates in words ("November 3rd, 2026"): convert to 2026-11-03.
- payment_terms: map clear wording to the enum before using 'other':
  "within 15/30/60 days", "15/30/60 days to pay", "Net 30" -> net_15 / net_30 / net_60;
  "payable on receipt", "due on receipt", "pay now" -> due_on_receipt;
  vague or missing wording ("whenever is convenient") -> unclear.
  Use 'other' only for clear terms that fit none of these (e.g. "Net 45").
"""

EXAMPLES = """
One example per layout (input -> key fields):

1. Email
   "Thanks for the order on March 2nd, 2026. ... 3 x desk fan at $20.00 each. That comes to $60.00 in total.
    Your PO was PO-11111. Please pay within 15 days."
   -> document_type=invoice, invoice_date=2026-03-02, po_number=PO-11111, stated_total=60.00,
      calculated_total=60.00, conflict_detected=false, payment_terms=net_15

2. Receipt
   "RECEIPT R-99   07/04/26 ... 2 Mug @5.00 10.00 ... TOTAL USD 12.00 ... payable on receipt"  (no PO line)
   -> document_type=receipt, invoice_date=2026-04-07, po_number=null, stated_total=12.00,
      calculated_total=10.00, conflict_detected=true, payment_terms=due_on_receipt

3. Table invoice
   "INVOICE INV-77  Date: 2026-06-30  PO number: see attached master agreement ... TOTAL DUE (USD): 90.00
    Terms: 60 days to pay"
   -> document_type=invoice, invoice_date=2026-06-30, po_number=null (the number is not in this document),
      po_note="see attached master agreement", payment_terms=net_60
"""

SYSTEM = ("You extract data from vendor documents. Use only what the document says.\n"
          + (RULES + EXAMPLES if FEW_SHOT else ""))


sys.path.insert(0, str(HERE / "tools"))
from validate import validate   # semantic checks: arithmetic, fabricated values, dates (TS 4.3 K3)

MAX_RETRIES = 3   # learner decision: 3 retries, then human review


def call(client, messages):
    resp = client.messages.create(
        model=MODEL,
        max_tokens=4000,
        system=SYSTEM,
        tools=[TOOL],
        tool_choice={"type": "tool", "name": "extract_invoice"},   # forced: always returns the tool call (TS 4.3 K2, S3)
        messages=messages,
    )
    return next(b for b in resp.content if b.type == "tool_use"), resp


def extract(client, doc_id):
    text = (HERE / "docs" / f"{doc_id}.txt").read_text()
    messages = [{"role": "user", "content": f"<document id=\"{doc_id}\">\n{text}\n</document>"}]
    block, resp = call(client, messages)
    result = {"doc_id": doc_id, **block.input}
    for attempt in range(1, MAX_RETRIES + 1):
        errors = validate(result, text)
        if not errors:
            break
        print(f"  {doc_id} retry {attempt}: " + "; ".join(errors))
        # Retry with the document (already in the history), the failed extraction and the specific errors (TS 4.4 S1)
        messages += [
            {"role": "assistant", "content": resp.content},
            {"role": "user", "content": [{
                "type": "tool_result", "tool_use_id": block.id, "is_error": True,
                "content": "Validation failed:\n- " + "\n- ".join(errors)
                           + "\nRe-read the document and call extract_invoice again with corrected values. "
                             "If the document does not contain a value, use null where allowed; never invent one.",
            }]},
        ]
        block, resp = call(client, messages)
        result = {"doc_id": doc_id, **block.input}
    result_errors = validate(result, text)
    if result_errors:
        print(f"  {doc_id} STILL FAILING: " + "; ".join(result_errors))
    # Learner decisions: these go to a human instead of being trusted automatically.
    reasons = []
    if result_errors:
        reasons.append("validation still failing after retries")
    if result.get("conflict_detected"):
        reasons.append("stated total differs from line items")
    if result.get("po_number") is None and result.get("po_note"):
        reasons.append("PO referenced but not in this document: " + result["po_note"])
    # Step 5 (learner decision, from calibration): 'other' terms were confidently wrong, so route by value.
    if result.get("payment_terms") == "other":
        reasons.append("payment_terms is 'other'")
    # Ongoing stratified spot check (TS 5.5 S1): ~5% of otherwise-clean docs go to a human anyway.
    if not reasons and random.random() < SPOT_CHECK_RATE:
        reasons.append("random spot check (5%)")
    result["needs_review"] = bool(reasons)
    result["review_reasons"] = reasons
    return result


def main(doc_ids):
    client = anthropic.Anthropic()
    out_dir = HERE / (os.environ.get("OUT_DIR")
                      or ("extractions-po-required" if PO_REQUIRED else "extractions"))
    out_dir.mkdir(exist_ok=True)
    for doc_id in doc_ids:
        result = extract(client, doc_id)
        (out_dir / f"{doc_id}.json").write_text(json.dumps(result, indent=2))
        print(f"{doc_id}: po_number={result['po_number']!r}  terms={result['payment_terms']}  "
              f"conflict={result['conflict_detected']}  review={result['review_reasons'] or '-'}")


if __name__ == "__main__":
    main(sys.argv[1:] or ["DOC-001"])
