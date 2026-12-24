"""Shared schema types for Cortex v1alpha1 resources."""

from __future__ import annotations

from enum import Enum
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field

API_VERSION: Literal["cortex.nextera/v1alpha1"] = "cortex.nextera/v1alpha1"


class StrictModel(BaseModel):
    """Reject unknown fields so typos cannot silently widen a policy."""

    model_config = ConfigDict(extra="forbid", populate_by_name=True)


class Autonomy(str, Enum):
    SUPERVISED = "supervised"
    AUTONOMOUS = "autonomous"
    RESTRICTED = "restricted"


class FilesystemPermission(str, Enum):
    DENIED = "denied"
    WORKSPACE_ONLY = "workspace-only"


class NetworkPermission(str, Enum):
    DENIED = "denied"
    APPROVED_DESTINATIONS = "approved-destinations"


class MessagingPermission(str, Enum):
    DENIED = "denied"
    APPROVED_CHANNELS = "approved-channels"


class PurchasesPermission(str, Enum):
    DENIED = "denied"


class MemoryScope(str, Enum):
    NONE = "none"
    SALES = "sales"
    WORKSPACE = "workspace"


class ObjectMeta(StrictModel):
    name: str = Field(
        ...,
        min_length=1,
        max_length=63,
        pattern=r"^[a-z][a-z0-9-]*$",
        description="DNS-label style resource name.",
    )


class ResourceLimits(StrictModel):
    max_steps: int = Field(..., alias="maxSteps", ge=1, le=10_000)
    max_runtime_seconds: int = Field(..., alias="maxRuntimeSeconds", ge=1, le=86_400)
    budget_zar: float = Field(
        default=0,
        alias="budgetZAR",
        ge=0,
        le=0,
        description="v0.1 allows R0 additional spending only.",
    )


class Permissions(StrictModel):
    """Capability grants. Every field defaults to denied."""

    filesystem: FilesystemPermission = FilesystemPermission.DENIED
    network: NetworkPermission = NetworkPermission.DENIED
    messaging: MessagingPermission = MessagingPermission.DENIED
    purchases: PurchasesPermission = PurchasesPermission.DENIED


class MemorySpec(StrictModel):
    enabled: bool = False
    scope: MemoryScope = MemoryScope.NONE
