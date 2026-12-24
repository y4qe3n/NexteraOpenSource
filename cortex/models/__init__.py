"""Model providers.

This week uses no real provider calls and no paid APIs. The mock adapter
returns deterministic structured output.
"""

from cortex.models.base import ModelAdapter, ModelResult
from cortex.models.mock import MOCK_MODEL_NAME, MockModel

__all__ = [
    "MOCK_MODEL_NAME",
    "MockModel",
    "ModelAdapter",
    "ModelResult",
]
