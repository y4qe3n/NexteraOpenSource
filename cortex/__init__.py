"""Nextera Cortex modular monolith.

Day 1 established package boundaries and schemas. Day 2 adds the Typer CLI
and a mock model. Day 3 persists agents, missions, and run status in SQLite.
Day 4 adds a tool registry and a deny-by-default policy check. Day 5 adds
parameter-bound approval, cancel, step limits, and R0 budget enforcement.
Day 6 adds a structured completion report, redacted audit export, and
security tests for deny and approval gates. Day 7 documents local install
and records the v0.1 checklist. Studio adds a FastAPI operator API and a
local web console over the same store.
"""

__version__ = "0.1.0"
