"""Bind an approval to one exact tool name and parameter set."""

from __future__ import annotations

import hashlib
import json
from typing import Any


def canonical_arguments(arguments: dict[str, Any] | None) -> str:
    """Return a stable JSON encoding of tool arguments."""
    payload = arguments if isinstance(arguments, dict) else {}
    return json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str)


def action_fingerprint(tool_name: str, arguments: dict[str, Any] | None) -> str:
    """Hash the exact tool name and parameters an approval is bound to."""
    name = (tool_name or "").strip()
    encoded = f"{name}\n{canonical_arguments(arguments)}".encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def arguments_match(
    tool_name: str,
    arguments: dict[str, Any] | None,
    fingerprint: str,
) -> bool:
    """Return True only when the current action matches the approval binding."""
    return action_fingerprint(tool_name, arguments) == fingerprint
