"""Score extractions against labels.json: accuracy by field and by layout (TS 5.5).

    python3 tools/score.py                 # scores extractions/*.json
    python3 tools/score.py --sample 10     # also draw a stratified review sample
    python3 tools/score.py --dir extractions-batch   # score another folder

If extractions include "field_confidence": {"<field>": 0.0-1.0, ...}, the script
also shows accuracy per confidence band, so you can calibrate a review
threshold against labeled data (TS 5.5 S3) instead of trusting raw confidence.
"""
import json
import random
import sys
from collections import defaultdict
from pathlib import Path

HERE = Path(__file__).resolve().parent.parent
FIELDS = ["document_type", "vendor_name", "invoice_number", "po_number", "invoice_date",
          "stated_total", "calculated_total", "conflict_detected", "payment_terms", "line_items"]


def same(field, got, want):
    if field in ("stated_total", "calculated_total"):
        try:
            return abs(float(got) - float(want)) <= 0.01
        except (TypeError, ValueError):
            return False
    if field == "line_items":
        return isinstance(got, list) and len(got) == len(want)
    if isinstance(want, str) and isinstance(got, str):
        return got.strip().lower() == want.strip().lower()
    return got == want


def main():
    labels = {l["doc_id"]: l for l in json.loads((HERE / "labels.json").read_text())}
    src = sys.argv[sys.argv.index("--dir") + 1] if "--dir" in sys.argv else "extractions"
    exs = [json.loads(f.read_text()) for f in sorted((HERE / src).glob("*.json"))]
    if not exs:
        sys.exit("No extractions/*.json yet.")
    by_field, by_layout_field, bands = defaultdict(list), defaultdict(list), defaultdict(list)
    hi_conf = defaultdict(list)
    for ex in exs:
        lab = labels[ex["doc_id"]]
        for f in FIELDS:
            ok = same(f, ex.get(f), lab[f])
            by_field[f].append(ok)
            by_layout_field[(lab["layout"], f)].append(ok)
            c = (ex.get("field_confidence") or {}).get(f)
            if c is not None:
                bands[min(int(c * 10), 9)].append(ok)
                if c >= 0.9:
                    hi_conf[lab["layout"]].append((ex["doc_id"], f))
    allok = [o for v in by_field.values() for o in v]
    print(f"Overall field accuracy: {sum(allok) / len(allok):.1%}  ({len(exs)} documents)\n")
    layouts = sorted({l for l, _ in by_layout_field})
    print(f"{'field':<18}" + "".join(f"{l:>10}" for l in layouts) + f"{'all':>10}")
    for f in FIELDS:
        row = [by_layout_field[(l, f)] for l in layouts]
        print(f"{f:<18}" + "".join(f"{sum(r) / len(r):>10.0%}" if r else f"{'-':>10}" for r in row)
              + f"{sum(by_field[f]) / len(by_field[f]):>10.0%}")
    if bands:
        print("\nConfidence calibration (is 0.9 confidence really 90% correct?)")
        for b in sorted(bands):
            v = bands[b]
            print(f"  confidence {b / 10:.1f}-{(b + 1) / 10:.1f}: {sum(v) / len(v):6.1%} correct  (n={len(v)})")
    if "--sample" in sys.argv and hi_conf:
        k = int(sys.argv[sys.argv.index("--sample") + 1])
        rnd = random.Random(7)
        print(f"\nStratified review sample of high-confidence fields ({k} per layout, TS 5.5 S1):")
        for l, items in sorted(hi_conf.items()):
            for doc_id, f in rnd.sample(items, min(k, len(items))):
                print(f"  {l:<8} {doc_id} {f}")


if __name__ == "__main__":
    main()
