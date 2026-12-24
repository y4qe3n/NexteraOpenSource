"""Deny-by-default policy checks.

Day 4: a tool runs only when the agent permissions and the mission policy
both allow that exact tool. Agents cannot modify their own policies.
"""

from cortex.policies.engine import PolicyDecision, PolicyEngine

__all__ = [
    "PolicyDecision",
    "PolicyEngine",
]
