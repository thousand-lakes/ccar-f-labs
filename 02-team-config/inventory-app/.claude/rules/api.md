---
paths: ["src/api/**/*"]
---

# API handler conventions

- Handlers in src/api/ take and return plain dicts (JSON-ready).
- Dates leave the API as DD/MM/YYYY strings via utils.format_date.
- Money leaves the API as a float of dollars ONLY at the boundary; inside, use cents.
- Never raise on empty collections: return zeros/empty lists.
