"""Tool registry and gateway.

Day 4 ships a deny-by-default registry of safe local tools. Model-generated
tool requests are untrusted. The gateway checks policy before invocation.
There is no shell, network, or messaging tool.
"""

from cortex.tools.base import ToolCapability, ToolRequest, ToolResult
from cortex.tools.gateway import ToolGateway, default_workspace
from cortex.tools.registry import ToolRegistry, default_registry

__all__ = [
    "ToolCapability",
    "ToolGateway",
    "ToolRegistry",
    "ToolRequest",
    "ToolResult",
    "default_registry",
    "default_workspace",
]
