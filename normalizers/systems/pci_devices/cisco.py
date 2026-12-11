# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""Cisco UCS/CIMC Systems PCIeDevice normalizer.

Cisco UCS BMCs (CIMC) generally follow standard Redfish for PCIeDevices.
This normalizer handles Cisco-specific quirks if any are discovered.
Currently it inherits from the base normalizer with no overrides.

Common Cisco UCS PCIeDevice areas that may need overrides:
- DeviceType normalization
- Manufacturer/Model normalization
- PCIeInterface field mapping
- Slot information
"""

from typing import Any, Dict

from ...types import NormalizationContext
from .base import BaseSystemsPCIeDeviceNormalizer


class CiscoSystemsPCIeDeviceNormalizer(BaseSystemsPCIeDeviceNormalizer):
    """Cisco UCS/CIMC Systems PCIeDevice normalizer.

    Extend this class when Cisco-specific PCIeDevice quirks are found.
    Common areas that may need overrides:
    - DeviceType from Cisco OEM fields
    - Manufacturer/Model string normalization
    - PCIeInterface speed/width from Cisco-specific fields
    - Slot information
    """

    def field_map(self) -> Dict[str, Any]:
        m = super().field_map()
        # Add Cisco-specific overrides here when discovered
        # Example:
        # m["DeviceType"] = _cisco_device_type
        # m["Manufacturer"] = lambda ctx: "Cisco Systems, Inc."
        return m


def _cisco_device_type(ctx: NormalizationContext) -> Any:
    """Cisco-specific DeviceType normalization (placeholder for future quirks)."""
    return ctx.data.get("DeviceType")
