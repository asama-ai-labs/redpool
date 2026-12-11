# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""Cisco UCS/CIMC System EthernetInterface normalizer.

Cisco UCS BMCs (CIMC) generally follow standard Redfish for System EthernetInterfaces.
This normalizer handles Cisco-specific quirks if any are discovered.
Currently it inherits from the base normalizer with no overrides.

Common Cisco UCS EthernetInterface areas that may need overrides:
- MACAddress format normalization
- LinkStatus value mapping (Cisco may use different status strings)
- SpeedMbps derivation from Cisco-specific fields
- VLAN handling
"""

from typing import Any, Dict

from ...types import NormalizationContext
from .base import BaseEthernetInterfaceNormalizer


class CiscoSystemEthernetInterfaceNormalizer(BaseEthernetInterfaceNormalizer):
    """Cisco UCS/CIMC System EthernetInterface normalizer.

    Extend this class when Cisco-specific EthernetInterface quirks are found.
    Common areas that may need overrides:
    - MACAddress format normalization (Cisco may use different formats)
    - LinkStatus canonicalization
    - SpeedMbps from vendor OEM fields
    - VLAN ID normalization
    """

    def field_map(self) -> Dict[str, Any]:
        m = super().field_map()
        # Add Cisco-specific overrides here when discovered
        # Example:
        # m["MACAddress"] = _cisco_mac_address
        # m["LinkStatus"] = _cisco_link_status
        return m


def _cisco_mac_address(ctx: NormalizationContext) -> Any:
    """Cisco-specific MAC address normalization (placeholder for future quirks)."""
    return ctx.data.get("MACAddress")
