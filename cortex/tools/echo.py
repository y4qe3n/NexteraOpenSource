"""Safe local echo tool. Returns text. No filesystem, network, or shell."""

from __future__ import annotations

from typing import Any

from cortex.tools.base import ToolCapability, ToolContext


class EchoTool:
    name = "echo"
    capability = ToolCapability.NONE
    cost_zar = 0

    def invoke(self, arguments: dict[str, Any], context: ToolContext) -> str:
        del context
        text = arguments.get("text", "")
        if text is None:
            return ""
        return str(text)
