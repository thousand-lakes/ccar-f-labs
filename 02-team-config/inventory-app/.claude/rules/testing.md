---
paths: ["**/test_*.py"]
---

# Testing standards (Inventory team)

- Tests use the standard library `unittest`; no extra test frameworks.
- Test files are named `test_<module>.py` and live NEXT TO the module they test.
- Every bug fix comes with a test that fails before the fix.
- Money assertions compare integer cents, never floats.
- Run everything with: `python3 -m unittest discover -s . -p "test_*.py"`
