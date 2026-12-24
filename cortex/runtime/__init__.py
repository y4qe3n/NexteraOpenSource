"""Mission execution loop.

Day 2 runs one mission against the mock model, records the result in memory,
and applies a deterministic completion check.

Import submodules directly (`cortex.runtime.runner`,
`cortex.runtime.completion`) to avoid a store/runtime import cycle.
"""
