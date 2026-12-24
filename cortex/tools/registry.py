"""Tool registry. Default tools are local and safe. No shell or network."""

from __future__ import annotations

from cortex.tools.base import Tool
from cortex.tools.echo import EchoTool
from cortex.tools.workspace import WriteWorkspaceFileTool

FORBIDDEN_TOOL_NAMES = frozenset(
    {
        "shell",
        "bash",
        "sh",
        "zsh",
        "cmd",
        "powershell",
        "exec",
        "subprocess",
        "eval",
        "http",
        "https",
        "fetch",
        "curl",
        "wget",
        "network",
        "socket",
        "email",
        "send_email",
        "smtp",
        "send_message",
        "messaging",
    }
)


class ToolRegistryError(ValueError):
    """Raised when a tool cannot be registered."""


class ToolRegistry:
    """Name-to-tool map. Unknown names are absent; they are not invoked."""

    def __init__(self) -> None:
        self._tools: dict[str, Tool] = {}

    def register(self, tool: Tool) -> None:
        name = tool.name.strip()
        if not name:
            raise ToolRegistryError("tool name must be non-empty")
        if name in FORBIDDEN_TOOL_NAMES:
            raise ToolRegistryError(f"refusing to register forbidden tool: {name}")
        if name in self._tools:
            raise ToolRegistryError(f"tool already registered: {name}")
        self._tools[name] = tool

    def get(self, name: str) -> Tool | None:
        return self._tools.get(name)

    def names(self) -> tuple[str, ...]:
        return tuple(sorted(self._tools))

    def __contains__(self, name: object) -> bool:
        return isinstance(name, str) and name in self._tools


def default_registry() -> ToolRegistry:
    """Registry shipped with the runtime: echo and workspace file write."""
    registry = ToolRegistry()
    registry.register(EchoTool())
    registry.register(WriteWorkspaceFileTool())
    return registry
