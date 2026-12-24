"""Mission execution loop.

Day 5 runs one mission against the mock model, checks any tool requests
against deny-by-default policy, pauses for parameter-bound approval when
policy says review, enforces step and R0 limits, persists the result in
SQLite, and applies a deterministic completion check.

Import submodules directly (`cortex.runtime.runner`,
`cortex.runtime.completion`) to avoid a store/runtime import cycle.
"""
