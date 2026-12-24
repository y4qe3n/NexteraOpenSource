"""Mission execution loop.

Day 3 runs one mission against the mock model, persists the result in SQLite,
and applies a deterministic completion check.

Import submodules directly (`cortex.runtime.runner`,
`cortex.runtime.completion`) to avoid a store/runtime import cycle.
"""
