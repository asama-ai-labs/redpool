# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""ASUS System EthernetInterface normalizer.

ASUS servers generally follow standard Redfish for System EthernetInterfaces.
This normalizer handles ASUS-specific quirks if any are discovered.
Currently it inherits from the base normalizer with no overrides.

Common ASUS EthernetInterface areas that may need overrides:
- MACAddress format normalization
- LinkStatus value mapping (ASUS may use different status strings)
- SpeedMbps derivation from ASUS-specific fields
- VLAN handling
"""

from typing import Any, Dict

from ...types import NormalizationContext
from .base import BaseEthernetInterfaceNormalizer


class ASUSSystemEthernetInterfaceNormalizer(BaseEthernetInterfaceNormalizer):
    """ASUS System EthernetInterface normalizer.

    Extend this class when ASUS-specific EthernetInterface quirks are found.
    Common areas that may need overrides:
    - MACAddress format normalization (ASUS may use different formats)
    - LinkStatus canonicalization
    - SpeedMbps from vendor OEM fields
    - VLAN ID normalization
    """

    def field_map(self) -> Dict[str, Any]:
        m = super().field_map()
        # Add ASUS-specific overrides here when discovered
        # Example:
        # m["MACAddress"] = _asus_mac_address
        # m["LinkStatus"] = _asus_link_status
        return m


def _asus_mac_address(ctx: NormalizationContext) -> Any:
    """ASUS-specific MAC address normalization (placeholder for future quirks)."""
    return ctx.data.get("MACAddress")
