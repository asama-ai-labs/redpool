# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""Cisco UCS/CIMC Storage normalizer.

Cisco UCS BMCs (CIMC) generally follow standard Redfish for Storage resources.
This normalizer handles Cisco-specific quirks if any are discovered.
Currently it inherits from the base normalizer with no overrides.

Common Cisco UCS storage areas that may need overrides:
- Storage controller manufacturer normalization (Cisco may use "Cisco Systems, Inc.")
- Controller model/part number normalization
- RAID controller specific fields
"""

from typing import Any, Dict

from ...types import NormalizationContext
from .base import BaseStorageNormalizer


class CiscoStorageNormalizer(BaseStorageNormalizer):
    """Cisco UCS/CIMC Storage normalizer.

    Extend this class when Cisco-specific storage quirks are found.
    Common areas that may need overrides:
    - Storage controller manufacturer strings
    - Controller model/part number normalization
    - SupportedControllerProtocols normalization
    - Identifiers normalization
    """

    def field_map(self) -> Dict[str, Any]:
        m = super().field_map()
        # Add Cisco-specific overrides here when discovered
        # Example:
        # m["StorageControllers"] = _normalize_storage_controllers_cisco
        return m


def _normalize_storage_controllers_cisco(ctx: NormalizationContext) -> Any:
    """Cisco-specific storage controller normalization (placeholder for future quirks)."""
    return ctx.data.get("StorageControllers", [])
