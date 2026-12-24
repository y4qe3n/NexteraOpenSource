"""Persistence.

Day 3 stores agents, missions, and run status in a local SQLite file so a
mission survives a process restart. Day 4 also persists tool outcomes,
including denials. Day 5 persists parameter-bound approvals. No database
server.
"""

from cortex.storage.sqlite import INTERRUPTED_RECOVERY_NOTE, SQLiteStore

__all__ = [
    "INTERRUPTED_RECOVERY_NOTE",
    "SQLiteStore",
]
