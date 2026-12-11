# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""ASUS Chassis NetworkAdapter normalizer.

ASUS servers generally follow standard Redfish for NetworkAdapters.
This normalizer handles ASUS-specific quirks if any are discovered.
Currently it inherits from the base normalizer with no overrides.

Common ASUS NetworkAdapter areas that may need overrides:
- Manufacturer normalization (ASUS may use "ASUSTeK Computer Inc.")
- Controller/NetworkPort/NetworkDeviceFunction normalization
- Controller capabilities and link technology
"""

from typing import Any, Dict

from ...types import NormalizationContext
from .base import BaseNetworkAdapterNormalizer


class ASUSChassisNetworkAdapterNormalizer(BaseNetworkAdapterNormalizer):
    """ASUS Chassis NetworkAdapter normalizer.

    Extend this class when ASUS-specific NetworkAdapter quirks are found.
    Common areas that may need overrides:
    - Manufacturer string normalization
    - Controller model/part number
    - NetworkPort speed/LinkStatus
    - NetworkDeviceFunction capabilities
    """

    def field_map(self) -> Dict[str, Any]:
        m = super().field_map()
        # Add ASUS-specific overrides here when discovered
        # Example:
        # m["Manufacturer"] = lambda ctx: "ASUSTeK Computer Inc."
        # m["Controllers"] = _asus_normalize_controllers
        return m


def _asus_normalize_controllers(ctx: NormalizationContext) -> Any:
    """ASUS-specific controller normalization (placeholder for future quirks)."""
    return ctx.data.get("Controllers", [])
