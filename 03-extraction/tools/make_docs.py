"""Generate the Exercise 3 corpus: 100 vendor documents in three layouts + ground-truth labels.

Deterministic (seeded), so everyone gets the same corpus. Run from exercises/03-extraction:
    python3 tools/make_docs.py
"""
import json
import random
from datetime import date, timedelta
from pathlib import Path

R = random.Random(20261116)
OUT = Path(__file__).resolve().parent.parent
DOCS = OUT / "docs"
VENDORS = ["Galil Office Supply", "Northwind Furniture", "Carmel Print House", "Negev Coffee Roasters",
           "Blue Harbor IT", "Jaffa Cleaning Co.", "Sharon Catering", "Kinneret Logistics"]
ITEMS = [("Ergonomic chair", 189.0), ("Standing desk", 420.0), ("Toner cartridge", 64.5),
         ("Coffee beans 1kg", 31.0), ("Monitor arm", 79.9), ("Cleaning service (hour)", 45.0),
         ("Catering tray", 120.0), ("Pallet delivery", 210.0), ("Laptop stand", 39.0), ("Printer paper box", 22.75)]
TERMS = {"net_15": ["Net 15", "payment due within 15 days"], "net_30": ["Net 30", "please pay within 30 days"],
         "net_60": ["Net 60", "60 days to pay"], "due_on_receipt": ["Due on receipt", "payable on receipt"]}
MONTHS = ["January", "February", "March", "April", "May", "June", "July", "August",
          "September", "October", "November", "December"]


def money(x):
    return round(x + 1e-9, 2)


def ordinal(n):
    return f"{n}{'th' if 11 <= n % 100 <= 13 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')}"


def make(i):
    layout = ["table", "email", "receipt"][i % 3]
    vendor = R.choice(VENDORS)
    d = date(2026, 9, 1) + timedelta(days=R.randint(0, 75))
    lines = []
    for desc, price in R.sample(ITEMS, R.randint(1, 4)):
        q = R.randint(1, 6)
        lines.append({"description": desc, "quantity": q, "unit_price": price, "amount": money(q * price)})
    calc = money(sum(l["amount"] for l in lines))
    conflict = R.random() < 0.12
    stated = money(calc + R.choice([-10, 15, 20.5])) if conflict else calc
    po_mode = R.random()
    po = None if po_mode < 0.3 else f"PO-{R.randint(10000, 99999)}"
    po_external = po is None and po_mode < 0.1      # PO lives in a document we don't have
    term_key = R.choice(list(TERMS)) if R.random() > 0.12 else "unclear"
    inv = f"{['INV', 'IN', 'R'][i % 3]}-{2026}{i:04d}"
    label = {"doc_id": f"DOC-{i:03d}", "layout": layout, "document_type": "receipt" if layout == "receipt" else "invoice",
             "vendor_name": vendor, "invoice_number": inv, "po_number": po, "invoice_date": d.isoformat(),
             "currency": "USD", "line_items": lines, "stated_total": stated, "calculated_total": calc,
             "conflict_detected": conflict, "payment_terms": term_key}
    term_text = "Payment whenever is convenient for you" if term_key == "unclear" else \
        TERMS[term_key][0 if layout == "table" else 1]
    if layout == "table":
        rows = "\n".join(f"| {l['description']:<26} | {l['quantity']:>3} | {l['unit_price']:>8.2f} | {l['amount']:>9.2f} |" for l in lines)
        po_line = f"PO number: {po}" if po else ("PO number: see attached master agreement" if po_external else "")
        text = f"""{vendor.upper()}
INVOICE {inv}
Date: {d.isoformat()}
{po_line}
Bill to: ScaleOps Ltd.

| Description                | Qty | Unit (USD) | Amount (USD) |
|----------------------------|-----|------------|--------------|
{rows}

TOTAL DUE (USD): {stated:.2f}
Terms: {term_text}
"""
    elif layout == "email":
        parts = [f"{l['quantity']} x {l['description'].lower()} at ${l['unit_price']:.2f} each" for l in lines]
        po_sent = f" Your PO was {po}." if po else (" The PO reference is in the framework contract you signed with us." if po_external else "")
        text = f"""From: billing@{vendor.split()[0].lower()}.example
Subject: Invoice {inv}

Hi team,

Thanks again for the order on {MONTHS[d.month - 1]} {ordinal(d.day)}, {d.year}. As discussed we're billing you for {", ".join(parts)}.{po_sent}
That comes to ${stated:,.2f} in total. {term_text.capitalize()}.

Best,
Accounts, {vendor}
"""
    else:
        rows = "\n".join(f"{l['quantity']} {l['description'][:18]:<18} @{l['unit_price']:.2f}  {l['amount']:.2f}" for l in lines)
        text = f"""*** {vendor} ***
RECEIPT {inv}   {d.strftime('%d/%m/%y')}
--------------------------------
{rows}
--------------------------------
TOTAL USD {stated:.2f}
{'Ref ' + po if po else ''}
{term_text}
Thank you!
"""
    return label, text


def main():
    DOCS.mkdir(exist_ok=True)
    labels = []
    for i in range(1, 100):
        label, text = make(i)
        (DOCS / f"{label['doc_id']}.txt").write_text(text)
        labels.append(label)
    # DOC-100: an invoice buried in a very long contract appendix (for the batch failure step)
    label, text = make(100)
    filler = ("Clause {n}. The parties agree that the services described in Schedule {n} shall be "
              "performed with reasonable care and skill, and that any variation must be agreed in writing. ")
    appendix = "".join(filler.format(n=n) for n in range(1, 4000)) * 2
    (DOCS / "DOC-100.txt").write_text(text + "\n\nAPPENDIX A: MASTER SERVICES AGREEMENT\n" + appendix)
    labels.append(label)
    (OUT / "labels.json").write_text(json.dumps(labels, indent=1))
    print(f"wrote {len(labels)} documents to {DOCS} and labels.json")


if __name__ == "__main__":
    main()
