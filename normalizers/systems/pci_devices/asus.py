# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""ASUS Systems PCIeDevice normalizer.

ASUS servers generally follow standard Redfish for PCIeDevices.
This normalizer handles ASUS-specific quirks if any are discovered.
Currently it inherits from the base normalizer with no overrides.

Common ASUS PCIeDevice areas that may need overrides:
- DeviceType normalization
- Manufacturer/Model normalization
- PCIeInterface field mapping
- Slot information
"""

from typing import Any, Dict

from ...types import NormalizationContext
from .base import BaseSystemsPCIeDeviceNormalizer


class ASUSSystemsPCIeDeviceNormalizer(BaseSystemsPCIeDeviceNormalizer):
    """ASUS Systems PCIeDevice normalizer.

    Extend this class when ASUS-specific PCIeDevice quirks are found.
    Common areas that may need overrides:
    - DeviceType from ASUS OEM fields
    - Manufacturer/Model string normalization
    - PCIeInterface speed/width from ASUS-specific fields
    - Slot information
    """

    def field_map(self) -> Dict[str, Any]:
        m = super().field_map()
        # Add ASUS-specific overrides here when discovered
        # Example:
        # m["DeviceType"] = _asus_device_type
        # m["Manufacturer"] = lambda ctx: "ASUSTeK Computer Inc."
        return m


def _asus_device_type(ctx: NormalizationContext) -> Any:
    """ASUS-specific DeviceType normalization (placeholder for future quirks)."""
    return ctx.data.get("DeviceType")
