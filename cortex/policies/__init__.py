"""Deny-by-default policy checks.

Day 4: a tool runs only when the agent permissions and the mission policy
both allow that exact tool. Day 5: a matching `requiredApprovals` action
returns review instead of allow. Agents cannot modify their own policies.
"""

from cortex.policies.engine import POLICY_VERSION, PolicyDecision, PolicyEffect, PolicyEngine

__all__ = [
    "POLICY_VERSION",
    "PolicyDecision",
    "PolicyEffect",
    "PolicyEngine",
]
