# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""ASUS Memory DIMM normalizer.

ASUS servers generally follow standard Redfish for Memory resources.
This normalizer handles ASUS-specific quirks if any are discovered.
Currently it inherits from the base normalizer with no overrides.

Common ASUS memory areas that may need overrides:
- Manufacturer string normalization (ASUS may use "ASUSTeK Computer Inc.")
- PartNumber cleanup
- MemoryDeviceType/BaseModuleType normalization
- MemoryLocation generation for ASUS-specific slot layouts
"""

from typing import Any, Dict

from ...types import NormalizationContext
from .base import BaseMemoryNormalizer, memory_oem, memory_manufacturer


class ASUSMemoryNormalizer(BaseMemoryNormalizer):
    """ASUS Memory DIMM normalizer.

    Extend this class when ASUS-specific memory quirks are found.
    Common areas that may need overrides:
    - Manufacturer string normalization
    - PartNumber cleanup
    - MemoryDeviceType/BaseModuleType normalization
    - MemoryLocation for ASUS-specific slot layouts
    """

    def field_map(self) -> Dict[str, Any]:
        m = super().field_map()
        # Add ASUS-specific overrides here when discovered
        # Example:
        # m["Manufacturer"] = _asus_memory_manufacturer
        # m["PartNumber"] = _asus_memory_part_number
        # m["MemoryLocation"] = _asus_memory_location
        return m


def _asus_memory_manufacturer(ctx: NormalizationContext) -> Any:
    """ASUS-specific manufacturer normalization (placeholder for future quirks)."""
    return memory_manufacturer(ctx.data.get("Manufacturer"))


def _asus_memory_oem(ctx: NormalizationContext) -> Dict[str, Any]:
    """ASUS-specific Oem/Redpool extension (placeholder for future quirks)."""

    def _asus_extend(
        rp: Dict[str, Any], oem: Dict[str, Any], ctx: NormalizationContext
    ) -> None:
        # Add ASUS-specific Redpool extensions here when discovered
        # Example: copy Oem.ASUS fields to Oem.Redpool
        pass

    return memory_oem(ctx, extend=_asus_extend)
