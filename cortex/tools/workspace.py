"""Write a file inside the mission workspace. No path escape, no shell."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from cortex.tools.base import ToolCapability, ToolContext


class WorkspacePathError(ValueError):
    """Raised when a requested path would leave the workspace."""


class WriteWorkspaceFileTool:
    name = "write_workspace_file"
    capability = ToolCapability.FILESYSTEM
    cost_zar = 0

    def invoke(self, arguments: dict[str, Any], context: ToolContext) -> str:
        relative = arguments.get("path")
        if not isinstance(relative, str) or not relative.strip():
            raise WorkspacePathError("path must be a non-empty relative path")
        content = arguments.get("content", "")
        if content is None:
            content = ""
        target = resolve_workspace_path(context.workspace, relative)
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(str(content), encoding="utf-8")
        return str(target.relative_to(context.workspace.resolve()))


def resolve_workspace_path(workspace: Path, relative: str) -> Path:
    """Return an absolute path inside ``workspace``, or raise."""
    root = workspace.resolve()
    requested = Path(relative)
    if requested.is_absolute():
        raise WorkspacePathError("path must be relative to the workspace")
    if any(part == ".." for part in requested.parts):
        raise WorkspacePathError("path must not contain '..'")
    target = (root / requested).resolve()
    try:
        target.relative_to(root)
    except ValueError as exc:
        raise WorkspacePathError("path escapes the workspace") from exc
    return target
