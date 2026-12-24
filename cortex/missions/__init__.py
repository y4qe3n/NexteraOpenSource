"""Mission unit of work.

A mission is the unit of work: objective, assigned agents, inputs, expected
deliverables, dependencies, deadline, budget, permission policy, required
approvals, and completion criteria. Day 3 CLI commands create, run, and
report mission status from SQLite so state survives a restart. Day 4 mission
policy must allow a tool by exact name before the gateway will invoke it.
"""
