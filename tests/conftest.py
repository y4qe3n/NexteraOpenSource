"""Shared test fixtures."""

import pytest

from cortex.store import reset_store


@pytest.fixture(autouse=True)
def _isolated_store() -> None:
    reset_store()
    yield
    reset_store()
