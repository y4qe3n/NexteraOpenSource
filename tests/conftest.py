"""Shared test fixtures."""

from pathlib import Path

import pytest

from cortex.store import reset_store


@pytest.fixture(autouse=True)
def _isolated_store(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("CORTEX_DB", str(tmp_path / "cortex.db"))
    reset_store()
    yield
    reset_store()
