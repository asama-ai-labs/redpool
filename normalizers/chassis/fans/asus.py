# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Asama Inc.

"""ASUS Fan normalizer (via ThermalSubsystem).

ASUS servers generally follow standard Redfish for Fan resources.
This normalizer handles ASUS-specific quirks if any are discovered.
Currently it inherits from the base normalizer with no overrides.

Common ASUS fan areas that may need overrides:
- Fan name cleanup (ASUS may use different naming conventions)
- SpeedPercent derivation
- Status health state normalization
"""

from typing import Any, Dict

from ...types import NormalizationContext
from .base import BaseFanNormalizer


class ASUSFanNormalizer(BaseFanNormalizer):
    """ASUS Fan normalizer.

    Extend this class when ASUS-specific fan quirks are found.
    Common areas that may need overrides:
    - Fan name cleanup (strip vendor-specific suffixes)
    - SpeedPercent derivation from vendor OEM fields
    - Status health state normalization
    """

    def field_map(self) -> Dict[str, Any]:
        m = super().field_map()
        # Add ASUS-specific overrides here when discovered
        # Example:
        # m["Name"] = _asus_fan_name
        # m["SpeedPercent"] = _asus_speed_percent
        return m


def _asus_fan_name(ctx: NormalizationContext) -> Any:
    """ASUS-specific fan name cleanup (placeholder for future quirks)."""
    from .base import _fan_name

    return _fan_name(ctx)
