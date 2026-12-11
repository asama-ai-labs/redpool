# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""ASUS Storage normalizer.

ASUS servers generally follow standard Redfish for Storage resources.
This normalizer handles ASUS-specific quirks if any are discovered.
Currently it inherits from the base normalizer with no overrides.

Common ASUS storage areas that may need overrides:
- Storage controller manufacturer normalization (ASUS may use "ASUSTeK Computer Inc.")
- Controller model/part number normalization
- RAID controller specific fields
"""

from typing import Any, Dict

from ...types import NormalizationContext
from .base import BaseStorageNormalizer


class ASUSStorageNormalizer(BaseStorageNormalizer):
    """ASUS Storage normalizer.

    Extend this class when ASUS-specific storage quirks are found.
    Common areas that may need overrides:
    - Storage controller manufacturer strings
    - Controller model/part number normalization
    - SupportedControllerProtocols normalization
    - Identifiers normalization
    """

    def field_map(self) -> Dict[str, Any]:
        m = super().field_map()
        # Add ASUS-specific overrides here when discovered
        # Example:
        # m["StorageControllers"] = _normalize_storage_controllers_asus
        return m


def _normalize_storage_controllers_asus(ctx: NormalizationContext) -> Any:
    """ASUS-specific storage controller normalization (placeholder for future quirks)."""
    return ctx.data.get("StorageControllers", [])
