---
description: Map the structure of this codebase and how modules depend on each other
context: fork
allowed-tools: Read Grep Glob
argument-hint: "[folder to map, e.g. src/]"
---

Map the codebase in $ARGUMENTS (if empty, the whole repository).

1. List every package and module, with a one-line purpose for each.
2. Find the imports between modules and describe which module depends on which.
3. Point out wrapper modules that re-export other modules.

Return a compact summary: a module tree plus a dependency list. Keep it under 40 lines.
