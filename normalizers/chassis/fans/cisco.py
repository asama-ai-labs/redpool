# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""Cisco UCS/CIMC Fan normalizer (via ThermalSubsystem).

Cisco UCS BMCs (CIMC) generally follow standard Redfish for Fan resources.
This normalizer handles Cisco-specific quirks if any are discovered.
Currently it inherits from the base normalizer with no overrides.

Common Cisco UCS fan areas that may need overrides:
- Fan name cleanup (Cisco may use different naming conventions)
- SpeedPercent derivation
- Status health state normalization
"""

from typing import Any, Dict

from ...types import NormalizationContext
from .base import BaseFanNormalizer


class CiscoFanNormalizer(BaseFanNormalizer):
    """Cisco UCS/CIMC Fan normalizer.

    Extend this class when Cisco-specific fan quirks are found.
    Common areas that may need overrides:
    - Fan name cleanup (strip vendor-specific suffixes)
    - SpeedPercent derivation from vendor OEM fields
    - Status Health/State normalization
    """

    def field_map(self) -> Dict[str, Any]:
        m = super().field_map()
        # Add Cisco-specific overrides here when discovered
        # Example:
        # m["Name"] = _cisco_fan_name
        # m["SpeedPercent"] = _cisco_speed_percent
        return m


def _cisco_fan_name(ctx: NormalizationContext) -> Any:
    """Cisco-specific fan name cleanup (placeholder for future quirks)."""
    from .base import _fan_name

    return _fan_name(ctx)
