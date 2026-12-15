"""Exercise 3, step 4: extract documents with the Message Batches API (TS 4.5).

    .venv/bin/python batch.py submit              # all 100 docs, custom_id = doc_id
    .venv/bin/python batch.py submit DOC-100      # only the listed docs (resubmitting failures)
    .venv/bin/python batch.py status              # where is the last batch
    .venv/bin/python batch.py results             # save results, list failed custom_ids
    .venv/bin/python batch.py wait                # poll every 30 s, then show results
    .venv/bin/python batch.py table               # one line per saved extraction, no API call
    .venv/bin/python batch.py resubmit            # only last batch's failures, with their errors

Batch = one request per document, 50% cheaper, up to 24 h. No multi-turn: the
validation retry from extract.py can't run inside a batch request (TS 4.5 K3).
"""
import json
import sys
import time
from pathlib import Path

import anthropic

from extract import MODEL, SYSTEM, TOOL, HERE, validate

BATCH_ID_FILE = HERE / ".last_batch_id"
OUT = HERE / "extractions-batch"
FAILURES_FILE = HERE / ".last_failures.json"


def request_for(doc_id, text=None, errors=None):
    text = text if text is not None else (HERE / "docs" / f"{doc_id}.txt").read_text()
    content = f"<document id=\"{doc_id}\">\n{text}\n</document>"
    if errors:                                     # modified resubmission (TS 4.5 S3): one request,
        content += ("\n\nA previous extraction of this document failed these checks. "
                    "Re-read the document and fix them:\n- " + "\n- ".join(errors))
    return {
        "custom_id": doc_id,                       # how we find each result again (TS 4.5 K4)
        "params": {
            "model": MODEL,
            "max_tokens": 4000,
            "system": SYSTEM,
            "tools": [TOOL],
            "tool_choice": {"type": "tool", "name": "extract_invoice"},
            "messages": [{"role": "user", "content": content}],
        },
    }


def submit(client, doc_ids):
    doc_ids = doc_ids or sorted(p.stem for p in (HERE / "docs").glob("DOC-*.txt"))
    batch = client.messages.batches.create(requests=[request_for(d) for d in doc_ids])
    BATCH_ID_FILE.write_text(batch.id)
    print(f"Submitted {len(doc_ids)} requests as {batch.id} ({batch.processing_status})")


def status(client):
    b = client.messages.batches.retrieve(BATCH_ID_FILE.read_text().strip())
    c = b.request_counts
    print(f"{b.id}: {b.processing_status} | processing {c.processing}, succeeded {c.succeeded}, "
          f"errored {c.errored}, expired {c.expired}, canceled {c.canceled}")
    return b


def results(client):
    b = status(client)
    if b.processing_status != "ended":
        print("Not finished yet. Try again later.")
        return
    OUT.mkdir(exist_ok=True)
    failed, invalid = [], []
    for r in client.messages.batches.results(b.id):
        doc_id = r.custom_id                       # results arrive in any order: key by custom_id
        if r.result.type != "succeeded":
            detail = getattr(getattr(r.result, "error", None), "error", None)
            failed.append((doc_id, r.result.type, getattr(detail, "message", "")))
            continue
        block = next(x for x in r.result.message.content if x.type == "tool_use")
        data = {"doc_id": doc_id, **block.input}
        (OUT / f"{doc_id}.json").write_text(json.dumps(data, indent=2))
        errs = validate(data, (HERE / "docs" / f"{doc_id}.txt").read_text())
        if errs:
            invalid.append((doc_id, errs))
    print(f"\nSaved {len(list(OUT.glob('*.json')))} extractions to {OUT.name}/")
    print(f"Failed requests ({len(failed)}):")
    for doc_id, kind, msg in failed:
        print(f"  {doc_id}: {kind} {msg[:150]}")
    print(f"Succeeded but failed validation ({len(invalid)}):")
    for doc_id, errs in invalid:
        print(f"  {doc_id}: " + "; ".join(errs))
    todo = {d: [f"request {kind}: {msg}"] for d, kind, msg in failed} | dict(invalid)
    FAILURES_FILE.write_text(json.dumps(todo, indent=2))
    if todo:
        print(f"To resubmit only these {len(todo)}: .venv/bin/python batch.py resubmit")


def resubmit(client):
    todo = json.loads(FAILURES_FILE.read_text())
    if not todo:
        print("Nothing failed in the last batch.")
        return
    batch = client.messages.batches.create(
        requests=[request_for(d, errors=errs) for d, errs in todo.items()])
    BATCH_ID_FILE.write_text(batch.id)
    print(f"Resubmitted {len(todo)} ({', '.join(todo)}) as {batch.id} ({batch.processing_status})")


def table():
    rows = sorted(OUT.glob("DOC-*.json"))
    review = 0
    for p in rows:
        d = json.loads(p.read_text())
        errs = validate(d, (HERE / "docs" / f"{p.stem}.txt").read_text())
        why = (["validation"] if errs else []) + (["conflict"] if d["conflict_detected"] else []) \
            + (["PO elsewhere"] if d["po_note"] and not d["po_number"] else [])
        review += bool(why)
        print(f"{p.stem}  {d['document_type']:<7} {d['invoice_date'] or '-':<10} {str(d['po_number']):<9} "
              f"{d['stated_total'] or 0:>9.2f} {d['currency'] or '':<3} {d['payment_terms']:<14} "
              f"{'REVIEW: ' + ', '.join(why) if why else 'ok'}")
    print(f"\n{len(rows)} documents, {len(rows) - review} ok, {review} to human review")


def wait(client):
    while status(client).processing_status != "ended":
        time.sleep(30)
    results(client)


if __name__ == "__main__":
    cmd, args = (sys.argv[1] if len(sys.argv) > 1 else "status"), sys.argv[2:]
    if cmd == "table":
        table()
        sys.exit()
    client = anthropic.Anthropic()
    {"submit": lambda: submit(client, args), "status": lambda: status(client),
     "results": lambda: results(client), "wait": lambda: wait(client),
     "resubmit": lambda: resubmit(client)}[cmd]()
