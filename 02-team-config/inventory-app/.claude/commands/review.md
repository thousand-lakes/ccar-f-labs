---
description: Review the current uncommitted changes against the team standards
---

Review the current changes (`git diff` and `git diff --staged`) against the team standards:
CLAUDE.md, `.claude/rules/api.md` for files in `src/api/`, and `.claude/rules/testing.md` for test files.

For each problem, report: file and line, which standard it breaks, and a suggested fix.
Report only real violations. If there are none, say so in one line.
