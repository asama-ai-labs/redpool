# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""Cisco UCS/CIMC Chassis NetworkAdapter normalizer.

Cisco UCS BMCs (CIMC) generally follow standard Redfish for NetworkAdapters.
This normalizer handles Cisco-specific quirks if any are discovered.
Currently it inherits from the base normalizer with no overrides.

Common Cisco UCS NetworkAdapter areas that may need overrides:
- Manufacturer normalization (Cisco may use "Cisco Systems, Inc.")
- Controller/NetworkPort/NetworkDeviceFunction normalization
- Controller capabilities and link technology
"""

from typing import Any, Dict

from ...types import NormalizationContext
from .base import BaseNetworkAdapterNormalizer


class CiscoChassisNetworkAdapterNormalizer(BaseNetworkAdapterNormalizer):
    """Cisco UCS/CIMC Chassis NetworkAdapter normalizer.

    Extend this class when Cisco-specific NetworkAdapter quirks are found.
    Common areas that may need overrides:
    - Manufacturer string normalization
    - Controller model/part number
    - NetworkPort speed/LinkStatus
    - NetworkDeviceFunction capabilities
    """

    def field_map(self) -> Dict[str, Any]:
        m = super().field_map()
        # Add Cisco-specific overrides here when discovered
        # Example:
        # m["Manufacturer"] = lambda ctx: "Cisco Systems, Inc."
        # m["Controllers"] = _cisco_normalize_controllers
        return m


def _cisco_normalize_controllers(ctx: NormalizationContext) -> Any:
    """Cisco-specific controller normalization (placeholder for future quirks)."""
    return ctx.data.get("Controllers", [])
