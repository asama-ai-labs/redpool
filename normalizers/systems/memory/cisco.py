# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""Cisco UCS/CIMC Memory DIMM normalizer.

Cisco UCS BMCs (CIMC) generally follow standard Redfish for Memory resources.
This normalizer handles Cisco-specific quirks if any are discovered.
Currently it inherits from the base normalizer with no overrides.

Common Cisco UCS memory areas that may need overrides:
- Manufacturer string normalization (Cisco may use "Cisco Systems, Inc.")
- PartNumber cleanup (strip trailing whitespace)
- MemoryDeviceType/BaseModuleType normalization
- MemoryLocation generation for Cisco-specific slot layouts
"""

from typing import Any, Dict

from ...types import NormalizationContext
from .base import BaseMemoryNormalizer, memory_oem, memory_manufacturer


class CiscoMemoryNormalizer(BaseMemoryNormalizer):
    """Cisco UCS/CIMC Memory DIMM normalizer.

    Extend this class when Cisco-specific memory quirks are found.
    Common areas that may need overrides:
    - Manufacturer string normalization
    - PartNumber cleanup
    - MemoryDeviceType/BaseModuleType normalization
    - MemoryLocation for Cisco-specific slot layouts
    """

    def field_map(self) -> Dict[str, Any]:
        m = super().field_map()
        # Add Cisco-specific overrides here when discovered
        # Example:
        # m["Manufacturer"] = _cisco_memory_manufacturer
        # m["PartNumber"] = _cisco_memory_part_number
        # m["MemoryLocation"] = _cisco_memory_location
        return m


def _cisco_memory_manufacturer(ctx: NormalizationContext) -> Any:
    """Cisco-specific manufacturer normalization (placeholder for future quirks)."""
    return memory_manufacturer(ctx.data.get("Manufacturer"))


def _cisco_memory_oem(ctx: NormalizationContext) -> Dict[str, Any]:
    """Cisco-specific Oem/Redpool extension (placeholder for future quirks)."""

    def _cisco_extend(
        rp: Dict[str, Any], oem: Dict[str, Any], ctx: NormalizationContext
    ) -> None:
        # Add Cisco-specific Redpool extensions here when discovered
        # Example: copy Oem.Cisco fields to Oem.Redpool
        pass

    return memory_oem(ctx, extend=_cisco_extend)
