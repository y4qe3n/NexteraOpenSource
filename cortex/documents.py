"""Load JSON or YAML resource documents from disk."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any

import yaml


class DocumentError(ValueError):
    """Raised when a file cannot be read as a JSON or YAML mapping."""


def load_mapping(path: Path) -> dict[str, Any]:
    """Read ``path`` as a JSON or YAML object.

    Format is chosen from the suffix (``.json``, ``.yaml``, ``.yml``). Other
    suffixes try JSON first, then YAML.
    """
    if not path.is_file():
        raise DocumentError(f"file not found: {path}")

    text = path.read_text(encoding="utf-8")
    suffix = path.suffix.lower()

    try:
        if suffix in {".yaml", ".yml"}:
            data = yaml.safe_load(text)
        elif suffix == ".json":
            data = json.loads(text)
        else:
            data = _load_json_or_yaml(text)
    except (json.JSONDecodeError, yaml.YAMLError) as exc:
        raise DocumentError(f"could not parse {path}: {exc}") from exc

    if not isinstance(data, dict):
        raise DocumentError(f"{path} must contain a JSON or YAML object")
    return data


def _load_json_or_yaml(text: str) -> Any:
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        return yaml.safe_load(text)
