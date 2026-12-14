# Inventory app (sandbox for Exercise 2)

A tiny pretend team project. Two tests fail on purpose:

    python3 -m unittest discover -s . -p "test_*.py"

Layout:
- src/api/        request handlers
- src/models/     data classes
- src/reports/    report builders
- src/utils/      helpers; `src/utils/__init__.py` is a wrapper that re-exports them
- mcp/            two local MCP servers (team: stock; personal: scratch notes)
- docs/           team standards to wire into Claude Code
