# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""Cisco UCS/CIMC NetworkInterface normalizer.

Cisco UCS BMCs (CIMC) generally follow standard Redfish for NetworkInterfaces.
This normalizer handles Cisco-specific quirks if any are discovered.
Currently it inherits from the base normalizer with no overrides.

Common Cisco UCS NetworkInterface areas that may need overrides:
- NetworkDeviceFunctions/NetworkPorts link normalization
- Status health state mapping
"""

from typing import Any, Dict

from .base import BaseNetworkInterfaceNormalizer


class CiscoNetworkInterfaceNormalizer(BaseNetworkInterfaceNormalizer):
    """Cisco UCS/CIMC NetworkInterface normalizer.

    Extend this class when Cisco-specific NetworkInterface quirks are found.
    Common areas that may need overrides:
    - NetworkDeviceFunctions/NetworkPorts link canonicalization
    - Status health/state normalization
    """

    def field_map(self) -> Dict[str, Any]:
        m = super().field_map()
        # Add Cisco-specific overrides here when discovered
        return m
