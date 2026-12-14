"""Semantic validation for one extraction (TS 4.3 K3, TS 4.4).

A strict schema via tool_use already guarantees the JSON *shape*. This catches
problems a schema can't: wrong arithmetic, fabricated values, bad dates.

    python3 tools/validate.py extractions/DOC-001.json        # one file
    python3 tools/validate.py extractions/                    # every file

Use the error list it prints as the feedback in your retry request (TS 4.4 S1).
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
TERMS = {"net_15", "net_30", "net_60", "due_on_receipt", "unclear", "other"}
REQUIRED = ["doc_id", "document_type", "vendor_name", "invoice_number", "po_number", "invoice_date",
            "currency", "line_items", "stated_total", "calculated_total", "conflict_detected", "payment_terms"]


def validate(ex: dict, doc_text: str) -> list:
    errs = [f"missing field '{k}'" for k in REQUIRED if k not in ex]
    if errs:
        return errs
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", str(ex["invoice_date"] or "")):
        errs.append(f"invoice_date '{ex['invoice_date']}' is not YYYY-MM-DD")
    if ex["po_number"] is not None and str(ex["po_number"]) not in doc_text:
        errs.append(f"po_number '{ex['po_number']}' does not appear in the document (fabricated?)")
    if ex["invoice_number"] and str(ex["invoice_number"]) not in doc_text:
        errs.append(f"invoice_number '{ex['invoice_number']}' does not appear in the document")
    total = 0.0
    for n, li in enumerate(ex["line_items"], 1):
        try:
            if abs(li["quantity"] * li["unit_price"] - li["amount"]) > 0.01:
                errs.append(f"line {n}: quantity x unit_price = {li['quantity'] * li['unit_price']:.2f}, "
                            f"but amount is {li['amount']}")
            total += li["amount"]
        except (KeyError, TypeError):
            errs.append(f"line {n}: needs numeric quantity, unit_price and amount")
    if abs(total - (ex["calculated_total"] or 0)) > 0.01:
        errs.append(f"calculated_total {ex['calculated_total']} != sum of line amounts {total:.2f}")
    mismatch = abs((ex["stated_total"] or 0) - (ex["calculated_total"] or 0)) > 0.01
    if mismatch != bool(ex["conflict_detected"]):
        errs.append(f"conflict_detected is {ex['conflict_detected']} but stated_total "
                    f"{ex['stated_total']} vs calculated_total {ex['calculated_total']} "
                    f"{'differ' if mismatch else 'match'}")
    if ex["payment_terms"] not in TERMS:
        errs.append(f"payment_terms '{ex['payment_terms']}' not in {sorted(TERMS)}")
    if ex["payment_terms"] == "other" and not ex.get("payment_terms_detail"):
        errs.append("payment_terms is 'other' but payment_terms_detail is empty")
    return errs


def main(target):
    p = Path(target)
    files = sorted(p.glob("*.json")) if p.is_dir() else [p]
    bad = 0
    for f in files:
        ex = json.loads(f.read_text())
        doc = (HERE / "docs" / f"{ex.get('doc_id', f.stem)}.txt").read_text()
        errs = validate(ex, doc)
        bad += bool(errs)
        print(f"{f.stem}: {'OK' if not errs else ''}")
        for e in errs:
            print(f"   - {e}")
    print(f"\n{len(files) - bad}/{len(files)} passed")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else str(HERE / "extractions"))
